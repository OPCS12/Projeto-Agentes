import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from otavio.painel import historico


class Painel(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)
        self.enterContext(patch.dict("os.environ", {"OTAVIO_PAINEL_DIR": tmp.name}))
        self.app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"),
                                     default_timeout=20).run()
        self.assertFalse(self.app.exception)

    def test_simular(self):
        a = self.app
        a.selectbox[2].select("Correção científica")
        a.button[1].click().run()
        self.assertFalse(a.exception)
        self.assertIn("8 chamadas", a.success[0].value)
        self.assertEqual(len(a.expander), 4)
        a.number_input[-1].set_value(1)
        a.button[1].click().run()
        self.assertFalse(a.exception)
        self.assertIn("Bloqueada", a.warning[0].value)
        self.assertEqual(len(historico(self.pasta / "painel.sqlite3")), 2)
        a.selectbox[-1].select_index(1).run()
        self.assertIn("8 chamadas", a.success[0].value)

    def test_consulta(self):
        a = self.app
        a.text_input[0].set_value("Projeto")
        a.text_area[0].set_value("Pergunta?")
        a.text_input[1].set_value("software").run()
        self.assertFalse(a.get("download_button")[0].disabled)
        with patch("otavio.science.HTTP.get", return_value=b'{"esearchresult":{"idlist":[],"count":"0"}}'):
            a.button[0].click().run()
        self.assertFalse(a.exception)
        self.assertIn("Nenhum registro", a.info[0].value)
        a.selectbox[0].select("PDF local").run()
        self.assertTrue(a.button[0].disabled)

    def test_anexar_e_limpar(self):
        a = self.app
        a.selectbox[0].select("Crossref").run()
        a.text_input[1].set_value("10.1234/test").run()
        dados = b'{"message":{"DOI":"10.1234/test","title":["Teste"]}}'
        with patch("otavio.science.HTTP.get", return_value=dados):
            a.button[0].click().run()
        self.assertFalse(a.exception)
        a.button[1].click().run()
        self.assertEqual(len(a.session_state["colecao"]), 1)
        a.button[2].click().run()
        self.assertFalse(a.session_state["colecao"])

    def test_reabrir_protocolo(self):
        a = self.app
        a.text_input[0].set_value("Projeto A")
        a.text_area[0].set_value("Qual pergunta?")
        next(b for b in a.button if b.label == "Salvar projeto").click().run()
        self.assertFalse(a.exception)
        a = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=20).run()
        next(b for b in a.button if b.label == "Abrir última versão").click().run()
        self.assertFalse(a.exception)
        self.assertEqual(a.text_input[0].value, "Projeto A")
        self.assertEqual(a.text_area[0].value, "Qual pergunta?")
