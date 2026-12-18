import json
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import httpx2
from agents import AgentOutputSchema
from openai import AsyncOpenAI

from otavio.budget import BudgetBlocked, Tariff, Usage
from otavio.config import create_ledger
from otavio.contratos import Plano
from otavio.controlador import executar
from otavio.fluxo import Saldo
from otavio.protecao import Preco, enviar as despacho
from otavio.sdk import equipe
from otavio.simulacao import exemplo


async def enviar(*args):
    with patch("otavio.protecao.PAGAMENTOS_ATIVOS", True):
        return await despacho(*args)


class Protecao(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "teste.db"
        self.ledger = create_ledger(self.db)
        self.calls = []
        self.entrada = 100
        self.status = 200
        self.uso = dict(input_tokens=100, output_tokens=40, total_tokens=140,
                        input_tokens_details=dict(cached_tokens=20),
                        output_tokens_details=dict(reasoning_tokens=30))
        self.cliente = AsyncOpenAI(
            api_key="teste-local", max_retries=0, base_url="https://local.invalid/v1",
            http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(self.responder)))
        self.addAsyncCleanup(self.cliente.close)
        agente = equipe()["orientador"]
        preco = Preco(agente.model, Tariff(Decimal(2), Decimal(4), Decimal(1)),
                      "Valores fictícios", datetime.now(UTC) + timedelta(days=1))
        self.medidor = SimpleNamespace(
            tarifa=preco, identificador=agente.model, papel="orientador",
            ledger=self.ledger, run="teste", reservar=Mock(),
            teto=Saldo(tokens=5000, micros_usd=20000))
        self.params = dict(input="teste", system_instructions="simulação",
                           model_settings=agente.model_settings, output_schema=AgentOutputSchema(Plano))

    def responder(self, request):
        self.calls.append(json.loads(request.content))
        if request.url.path.endswith("input_tokens"):
            return httpx2.Response(200, json={"object": "response.input_tokens",
                                             "input_tokens": self.entrada})
        return httpx2.Response(self.status, json=dict(
            id="resp_local", model=self.medidor.identificador, output=[],
            status="completed", usage=self.uso))

    async def test_reserva_e_liquidacao(self):
        await enviar(self.cliente, self.medidor, self.params)
        self.assertEqual(len(self.calls), 2)
        for campo, valor in self.calls[0].items():
            self.assertEqual(self.calls[1][campo], valor)
        self.assertEqual(self.calls[1]["max_output_tokens"], 4096)
        self.assertEqual(self.ledger.summary()[0][3:], ("settled", 340, 140, 1))

    async def test_excesso_antes_de_gerar(self):
        self.entrada = 905
        with self.assertRaises(BudgetBlocked):
            await enviar(self.cliente, self.medidor, self.params)
        self.assertEqual(len(self.calls), 1)
        self.assertFalse(self.ledger.summary())

    async def test_sem_retry(self):
        from openai import InternalServerError
        self.status = 500
        with self.assertRaises(InternalServerError):
            await enviar(self.cliente, self.medidor, self.params)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.ledger.summary()[0][3], "uncertain")

    async def test_reserva_abandonada(self):
        self.ledger.reserve("anterior", "editor", "teste", Usage(100, 100))
        with self.assertRaises(BudgetBlocked):
            await enviar(self.cliente, self.medidor, self.params)
        self.assertEqual(len(self.calls), 1)

    async def test_tarifa_expirada(self):
        from dataclasses import replace
        self.medidor.tarifa = replace(self.medidor.tarifa, validade=datetime.now(UTC))
        with self.assertRaises(BudgetBlocked):
            await enviar(self.cliente, self.medidor, self.params)
        self.assertFalse(self.calls)

    async def test_custo_excessivo(self):
        self.medidor.teto = Saldo(tokens=5000, micros_usd=100)
        with self.assertRaises(BudgetBlocked):
            await enviar(self.cliente, self.medidor, self.params)
        self.assertEqual(len(self.calls), 1)
        self.assertFalse(self.ledger.summary())

    async def test_desativado(self):
        with self.assertRaises(BudgetBlocked):
            await despacho(self.cliente, self.medidor, self.params)
        self.assertFalse(self.calls)
        with self.assertRaises(BudgetBlocked):
            await executar(exemplo(), self.db, None, saldo=self.medidor.teto, teto=self.medidor.teto)
        self.assertFalse(self.ledger.summary())

    async def test_tarifa_incompativel(self):
        self.medidor.identificador = "outro"
        with self.assertRaises(BudgetBlocked):
            await enviar(self.cliente, self.medidor, self.params)
        self.assertFalse(self.calls)

    async def test_sem_uso(self):
        self.uso = None
        with self.assertRaises(BudgetBlocked):
            await enviar(self.cliente, self.medidor, self.params)
        self.assertEqual(self.ledger.summary()[0][3], "uncertain")
