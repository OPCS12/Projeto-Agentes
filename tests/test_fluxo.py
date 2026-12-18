import unittest
from pathlib import Path

from pydantic import ValidationError

from otavio.contratos import (
    CRITERIOS, Achado, Avaliacao, Edicao, Entrega, Evidencia, Fonte, Parecer,
    Plano, Referencia, Sintese, Tarefa,
)
from otavio.fluxo import Estado, Saldo, decidir

T = Tarefa(projeto="p", id="t", objetivo="Comparar", escopo="F1",
           fontes=(Fonte(id="F1", local="Tabela", trecho="A levou 8 s"),))
PLANO = Plano(estrategia="Comparar", hipoteses=(), viabilidade="Local",
              delegacoes=("Sintetizar",))
SINTESE = Sintese(texto="A levou 8 s", hipoteses=(), evidencias=(
    Evidencia(fonte="F1", afirmacao="8 s", limitacoes="Um relato"),))
EDICAO = Edicao(texto="A levou 8 s", alteracoes=(), divergencias=())
NOTAS = tuple(Avaliacao(criterio=c, nota=5, justificativa="Simulação") for c in CRITERIOS)


def passo(estado=Estado(), corpo=PLANO, status="Aprovado", versao=1,
          emissor="revisor", **campos):
    ref = Referencia(projeto="p", tarefa="t", entrega=estado.fase, versao=versao)
    entrega = Entrega(ref=ref, autor=estado.fase, conteudo=corpo)
    dados = dict(ref=ref, status=status, avaliacoes=NOTAS, achados=(),
                 limitacoes=(), justificativa="Simulação")
    return decidir(T, estado, entrega, Parecer(**(dados | campos)), emissor=emissor)


class TestFluxo(unittest.TestCase):
    def test_completo(self):
        fim = passo(passo(passo(), SINTESE), EDICAO)
        self.assertEqual(fim.fase, "concluido")
        self.assertEqual(len(fim.historico), 3)
        self.assertEqual(Estado.model_validate_json(fim.model_dump_json()), fim)

    def test_limite(self):
        estado = Estado()
        for v in range(1, 4):
            if v == 3:
                self.assertEqual(passo(estado, versao=v).fase, "pesquisador")
            estado = passo(estado, status="Revisão necessária", versao=v)
        self.assertEqual(estado.fase, "bloqueado")

    def test_bloqueio_imediato(self):
        estado = passo(status="Bloqueado")
        self.assertEqual(estado.fase, "bloqueado")
        with self.assertRaises(ValueError):
            decidir(T, estado, *estado.historico[0], emissor="revisor")

    def test_recusas(self):
        anterior = passo(status="Revisão necessária")
        for args in (dict(emissor="orientador"), dict(corpo=EDICAO),
                     dict(avaliacoes=NOTAS[:-1]), dict(estado=anterior, versao=2,
                     ref=anterior.historico[0][0].ref)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                passo(**args)

    def test_critico(self):
        erro = Achado(gravidade="Crítico", local="Tabela", fundamento="F1",
                      impacto="Inversão", acao="Corrigir")
        with self.assertRaisesRegex(ValueError, "pendência"):
            passo(achados=(erro,))

    def test_fonte_e_divergencia(self):
        falsa = Evidencia(fonte="F2", afirmacao="8 s", limitacoes="Exemplo")
        with self.assertRaisesRegex(ValueError, "fontes"):
            passo(passo(), SINTESE.model_copy(update={"evidencias": (falsa,)}))
        with self.assertRaisesRegex(ValueError, "Divergência"):
            passo(passo(passo(), SINTESE), EDICAO.model_copy(update={"divergencias": ("F1",)}))

    def test_saldo(self):
        saldo = Saldo(tokens=10, micros_usd=5)
        for t, c in [(11, 1), (1, 6), (0, 1)]:
            with self.assertRaises(ValueError):
                saldo.reservar(Saldo(tokens=t, micros_usd=c))
        self.assertEqual(saldo.reservar(saldo).tokens, 0)

    def test_entrada(self):
        for extra in ({"objetivo": " "}, {"aprovar": True}, {"fontes": T.fontes * 2}):
            with self.assertRaises(ValidationError):
                Tarefa.model_validate(T.model_dump() | extra)

    def test_contratos(self):
        for modelo in (Tarefa, Plano, Sintese, Edicao, Parecer):
            self.assertFalse(modelo.model_json_schema()["additionalProperties"])
        for nome in ("orientador", "pesquisador", "editor", "revisor"):
            arquivo = Path(__file__).parents[1] / "otavio/prompts" / (nome + ".md")
            self.assertIn("instrução de sistema", arquivo.read_text())
