import json
import os
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import httpx2
from openai import AsyncOpenAI

from otavio.budget import BudgetBlocked
from otavio.config import create_ledger
from otavio.contratos import Referencia
from otavio.memoria import Memoria
from otavio.piloto import rodar, EnsaioLocal
from otavio.tarifas import TARIFAS


class Piloto(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)
        self.memoria = Memoria(self.pasta / "memoria.sqlite3")
        self.dados = dict(titulo="Teste", pergunta="Qual a prática?", orcamento_usd=0.50,
                          consultas=[{"resultado": {"records": [
                              dict(source="pubmed", identifier="123",
                                   abstract={"text": "Arquivar versões."})]}}])
        self.chave = self.memoria.salvar(self.dados)
        self.calls = []

    async def test_ensaio(self):
        r = await rodar(self.pasta, self.chave, "versões")
        self.assertEqual(r["tarefa"]["objetivo"], self.dados["pergunta"])
        self.assertEqual(r["estado"]["fase"], "concluido")
        self.assertIn("Arquivar", r["estado"]["historico"][-1][0]["conteudo"]["texto"])
        self.assertEqual(sum(c["chamadas"] for c in r["custos"]), 6)

    async def test_sem_chave(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}), self.assertRaises(BudgetBlocked):
            await rodar(self.pasta, self.chave, "versões", pago=True)

    def responder(self, request):
        corpo = json.loads(request.content)
        if request.url.path.endswith("input_tokens"):
            return httpx2.Response(200, json={"object": "response.input_tokens", "input_tokens": 100})
        self.calls.append(corpo["model"])
        entrada = corpo["input"]
        dados = json.loads(entrada if isinstance(entrada, str) else entrada[-1]["content"])
        ref = Referencia.model_validate(dados["ref"])
        papel = "revisor" if "entrega" in dados else ref.entrega
        saida = EnsaioLocal().gerar(papel, ref, dados)
        msg = dict(type="message", id="msg_1", role="assistant", status="completed",
                   content=[dict(type="output_text", annotations=[], text=saida.model_dump_json())])
        return httpx2.Response(200, json=dict(id="resp_1", model=corpo["model"], status="completed",
            output=[msg], usage=dict(input_tokens=100, output_tokens=20, total_tokens=120,
            input_tokens_details=dict(cached_tokens=0, cache_write_tokens=0))))

    async def simular_http(self):
        def cliente(**kwargs):
            return AsyncOpenAI(api_key="local", base_url="https://teste.invalid/v1", max_retries=0,
                               http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(self.responder)))
        livro = create_ledger(self.pasta / "financeiro.sqlite3")
        tarifas = {k: replace(v, validade=datetime.now(UTC)+timedelta(hours=1)) for k,v in TARIFAS.items()}
        with patch.dict(os.environ, {"OPENAI_API_KEY": "local"}), patch("otavio.protecao.AsyncOpenAI", cliente), \
             patch("otavio.piloto.TARIFAS", tarifas), patch("otavio.controlador.create_ledger", return_value=livro), \
             patch("otavio.piloto.create_ledger", return_value=livro):
            return await rodar(self.pasta, self.chave, "versões", pago=True)

    async def test_integracao_http(self):
        r = await self.simular_http()
        self.assertEqual(self.calls, ["gpt-6.2-sol"] * 4 + ["gpt-6.1-terra", "gpt-6.2-sol"])
        self.assertEqual(r["estado"]["fase"], "concluido")
        self.assertEqual(sum(c["micro_usd"] for c in r["custos"]), 2200)

    async def test_limite_protocolo(self):
        self.chave = self.memoria.salvar(self.dados | {"orcamento_usd": 0.01})
        r = await self.simular_http()
        self.assertEqual(r["estado"]["fase"], "bloqueado")
        self.assertEqual(self.calls, [])
