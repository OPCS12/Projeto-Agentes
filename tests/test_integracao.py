import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from agents import ModelResponse, Usage
from openai.types.responses import ResponseFunctionToolCall

from otavio.budget import Limit
from otavio.config import create_ledger
from otavio.controlador import executar
from otavio.fluxo import Saldo
from otavio.science import ScienceGateway
from otavio.sdk import equipe
from otavio.simulacao import Simulador, exemplo


class Consulta(Simulador):
    async def get_response(self, *, input, **kwargs):
        if len(self.chamadas) == 2:
            self.entrada = input
            self.chamadas.append("consulta")
            chamada = ResponseFunctionToolCall(
                type="function_call", call_id="consulta1", name="crossref_doi",
                arguments='{"doi":"10.1234/test"}',
            )
            return ModelResponse(output=[chamada], usage=Usage(), response_id=None)
        if len(self.chamadas) == 3:
            self.retorno = input[-1]["output"]
            input = self.entrada
        return await super().get_response(input=input, **kwargs)


class TestIntegracao(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.db = Path(pasta.name) / "unificado.db"
        self.gateway = ScienceGateway(self.db, transport=self)
        self.ledger = create_ledger(self.db)
        self.modelo = Consulta()

    def get(self, source, path, params):
        self.assertEqual(source, "crossref")
        return b'{"message":{"DOI":"10.1234/test","title":["Teste local"]}}'

    async def simular(self):
        return await executar(exemplo(), self.db, self.modelo, ciencia=self.gateway,
                              ledger=self.ledger, saldo=Saldo(tokens=100000, micros_usd=10000),
                              teto=Saldo(tokens=10000, micros_usd=1000))

    async def test_ferramenta_e_reserva_por_turno(self):
        agentes = equipe(self.modelo, ciencia=self.gateway, run="teste")
        self.assertEqual({k: len(a.tools) for k, a in agentes.items()},
                         dict(orientador=0, pesquisador=5, revisor=5, editor=0))
        self.assertEqual((await self.simular()).fase, "concluido")
        self.assertIn("Teste local", self.modelo.retorno)
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT agent,status FROM science_audit").fetchall(),
                             [("pesquisador", "ok")])
            self.assertEqual(db.execute("SELECT count(*) FROM charges WHERE state='settled'").fetchone(), (7,))

    async def test_sem_segunda_chamada(self):
        self.ledger.run = Limit(100000, 100000, 3)
        self.assertEqual((await self.simular()).fase, "bloqueado")
        self.assertEqual(self.modelo.chamadas, ["orientador", "revisor", "consulta"])
