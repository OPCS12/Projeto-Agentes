import tempfile
import unittest
from pathlib import Path

from otavio.memoria import Memoria, sintetizar, validar_referencia
from otavio.painel import simular, resumo_execucao


def protocolo(texto):
    fonte = dict(source="pubmed", identifier="123", doi="10.1234/abc", title="Estudo.",
                 abstract={"text": texto})
    item = {"resultado": {"records": [fonte, fonte]}}
    return dict(titulo="Estudo", pergunta="É reproduzível?", consultas=[item])


class TestMemoria(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.db = Path(pasta.name) / "memoria.sqlite3"
        self.m = Memoria(self.db)
        self.a = self.m.salvar(protocolo("Evidência observada. Dados públicos."))
        self.b = self.m.salvar(protocolo("Outro projeto."))

    def test_reabrir(self):
        m = Memoria(self.db)
        self.assertEqual(len(m.fontes(self.a)), 1)
        self.assertEqual(m.recuperar(self.b, "evidencia"), [])
        self.assertEqual(m.recuperar(self.a, '""!'), [])
        self.assertEqual(sintetizar(m.tarefa(self.a, "evidencia"))["trechos"][0]["citacao"],
                         "Evidência observada.")
        with self.assertRaises(ValueError):
            m.tarefa(self.a, "inexistente")

    def test_concorrencia(self):
        nova = self.m.salvar(protocolo("Novo."), *self.a)
        self.assertEqual(nova[1], 2)
        self.assertEqual(self.m.recuperar(nova, "observada"), [])
        self.assertTrue(self.m.recuperar(self.a, "observada"))
        with self.assertRaises(ValueError):
            self.m.salvar(protocolo("Atrasado"), *self.a)

    def test_evidencia(self):
        self.m.registrar(self.a, "Hipótese", {"texto": "suposição"})
        self.assertFalse(self.m.recuperar(self.a, "suposição"))
        with self.assertRaises(ValueError):
            self.m.registrar(self.a, "Evidência", dict(texto="X", citacao="inventada"), "F1")
        self.m.registrar(self.a, "Evidência", dict(texto="X", citacao="Dados públicos."), "F1")
        self.assertEqual(len(self.m.exportar(self.a[0])["registros"]), 2)
        self.assertFalse(self.m.exportar(self.b[0])["registros"])

    def test_parecer(self):
        self.m.registrar(self.a, "Síntese extrativa", sintetizar(self.m.tarefa(self.a, "dados")))
        alvo = self.m.exportar(self.a[0])["registros"][0]["id"]
        with self.assertRaises(ValueError):
            self.m.revisar(self.b, alvo, "Aprovado", "Teste")
        self.m.revisar(self.a, alvo, "Revisão necessária", "Conferir")
        dados = Memoria(self.db).exportar(self.a[0])
        self.assertEqual(dados["registros"][-1]["dados"]["rascunho"], alvo)

    def test_conferencia(self):
        f = self.m.fontes(self.a)["F1"]
        r = dict(status="ok", records=[dict(source="crossref", doi="https://doi.org/10.1234/ABC",
                                           title="Estudo")])
        self.assertEqual(validar_referencia(f, r), "DOI e título conferidos")
        r["records"][0]["title"] = "Outro"
        self.assertEqual(validar_referencia(f, r), "Título divergente")
        self.assertEqual(validar_referencia(f, {"status": "error"}), "Não confirmada")

    def test_arquivo_da_simulacao(self):
        banco = self.db.parent / "demo.db"
        identificador = simular(banco, "correcao", 3)
        self.m.registrar(self.a, "Simulação F1/F2", resumo_execucao(banco, identificador))
        dados = Memoria(self.db).exportar(self.a[0])["registros"][0]["dados"]
        self.assertEqual(len(dados["estado"]["historico"]), 4)
        self.assertEqual(sum(c["chamadas"] for c in dados["custos"]), 8)
        self.assertFalse(self.m.recuperar(self.a, "hardware"))
