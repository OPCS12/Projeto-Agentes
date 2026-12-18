import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from otavio.controlador import executar
from otavio.fluxo import Estado, Saldo
from otavio.sdk import equipe
from otavio.simulacao import Simulador, exemplo


class TestMVP(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "teste.db"
        self.tarefa = exemplo()
        self.modelo = Simulador()

    def test_perfis_sdk(self):
        agentes = equipe()
        simulados = equipe(self.modelo)
        esperado = {
            "orientador": ("gpt-6.2-sol", "high"),
            "pesquisador": ("gpt-6.2-sol", "medium"),
            "revisor": ("gpt-6.2-sol", "high"),
            "editor": ("gpt-6.1-terra", "medium"),
        }
        self.assertEqual(set(agentes), set(esperado))
        for nome, (modelo, esforco) in esperado.items():
            self.assertEqual(agentes[nome].model, modelo)
            self.assertIs(simulados[nome].model, self.modelo)
            for agente in (agentes[nome], simulados[nome]):
                self.assertEqual(agente.model_settings.reasoning.effort, esforco)

    async def rodar(self, chamadas=18):
        return await executar(self.tarefa, self.db, self.modelo,
                              saldo=Saldo(tokens=10000*chamadas, micros_usd=chamadas),
                              teto=Saldo(tokens=10000, micros_usd=1))

    async def test_correcao_persistida(self):
        self.modelo.cenario = "correcao"
        estado = await self.rodar()
        self.assertEqual(estado.fase, "concluido")
        self.assertEqual(self.modelo.chamadas, ["orientador", "revisor", "pesquisador",
                         "revisor", "pesquisador", "revisor", "editor", "revisor"])
        with closing(sqlite3.connect(self.db)) as db:
            atual, = db.execute("SELECT estado FROM execucoes").fetchone()
            self.assertEqual(Estado.model_validate_json(atual), estado)
            self.assertEqual(db.execute("SELECT count(*) FROM eventos").fetchone()[0], 8)
        texto = estado.historico[-1][0].conteudo.texto
        for trecho in ("8 s", "12 s", "10 s", "15 s", "F1", "F2", "Hipótese"):
            self.assertIn(trecho, texto)

    async def test_bloqueio(self):
        self.modelo.cenario = "bloqueio"
        self.assertEqual((await self.rodar()).fase, "bloqueado")
        self.assertEqual(self.modelo.chamadas, ["orientador", "revisor"])

    async def test_saldo(self):
        self.assertEqual((await self.rodar(1)).fase, "bloqueado")
        self.assertEqual(self.modelo.chamadas, ["orientador"])

    async def test_repeticao_e_isolamento(self):
        self.assertEqual((await self.rodar()).fase, "concluido")
        with self.assertRaises(sqlite3.IntegrityError):
            await self.rodar()
        self.assertEqual(len(self.modelo.chamadas), 6)
        self.tarefa = self.tarefa.model_copy(update={"projeto": "outro"})
        self.assertEqual((await self.rodar()).fase, "concluido")

    async def test_entrada_invalida(self):
        self.tarefa = self.tarefa.model_copy(update={"objetivo": " "})
        with self.assertRaises(ValueError):
            await self.rodar()
        self.assertFalse(self.modelo.chamadas)

    async def test_falha(self):
        def falhar(*args):
            raise RuntimeError("segredo-simulado")
        self.modelo.gerar = falhar
        self.assertEqual((await self.rodar()).fase, "bloqueado")
        self.assertEqual(self.modelo.chamadas, ["orientador"])
        self.assertNotIn(b"segredo-simulado", self.db.read_bytes())
