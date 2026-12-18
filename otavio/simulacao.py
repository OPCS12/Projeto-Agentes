"""Respostas sintéticas exclusivas do exemplo F1/F2."""
import json
from uuid import uuid4

from agents import Model, ModelResponse, Usage
from openai.types.responses import ResponseOutputMessage, ResponseOutputText

from .contratos import (
    CRITERIOS, Achado, Avaliacao, Edicao, Evidencia, Fonte, Parecer, Plano,
    Referencia, Sintese, Tarefa,
)

FONTES = (
    Fonte(id="F1", local="Tabela 1", trecho="X: A levou 8 s e B levou 12 s."),
    Fonte(id="F2", local="Tabela 2", trecho="Y: A levou 15 s e B levou 10 s."),
)
TEXTO = ("Em X, A foi mais rápida (8 s contra 12 s, F1, tabela 1). "
         "Em Y, B foi mais rápida (10 s contra 15 s, F2, tabela 2). "
         "Os dois relatos não sustentam superioridade universal de A.")


def exemplo():
    return Tarefa(projeto="demonstracao", id=uuid4().hex, objetivo="A é sempre mais rápida?",
                  escopo="Somente os dois relatos fictícios", fontes=FONTES)


class Simulador(Model):
    def __init__(self, cenario="normal"):
        self.cenario = cenario
        self.chamadas = []

    def validar(self, dados):
        if dados["tarefa"]["fontes"] != [f.model_dump() for f in FONTES]:
            raise ValueError("Simulação restrita a F1/F2")

    async def get_response(self, *, input, **kwargs):
        dados = json.loads(input if isinstance(input, str) else input[-1]["content"])
        self.validar(dados)
        ref = Referencia.model_validate(dados["ref"])
        papel = "revisor" if "entrega" in dados else ref.entrega
        self.chamadas.append(papel)
        saida = self.gerar(papel, ref, dados)
        texto = ResponseOutputText(type="output_text", text=saida.model_dump_json(), annotations=[])
        msg = ResponseOutputMessage(id="msg_" + uuid4().hex, type="message",
                                    status="completed", role="assistant", content=[texto])
        return ModelResponse(output=[msg], usage=Usage(), response_id=None)

    async def stream_response(self, **kwargs):
        raise NotImplementedError

    def gerar(self, papel, ref, dados):
        corrigir = (self.cenario == "correcao" and ref.entrega == "pesquisador"
                    and ref.versao == 1)
        if papel == "orientador":
            return Plano(estrategia="Comparar tempos por conjunto, sem extrapolar.",
                         hipoteses=("O desempenho pode variar entre conjuntos.",),
                         viabilidade="Duas tabelas locais. Hardware desconhecido.",
                         delegacoes=("Pesquisador compara F1 e F2", "Editor preserva ressalvas"))
        if papel == "pesquisador":
            return Sintese(texto="A sempre vence." if corrigir else TEXTO,
                           evidencias=tuple(Evidencia(fonte=f.id, afirmacao=f.trecho,
                                                     limitacoes="Hardware desconhecido")
                                            for f in FONTES),
                           hipoteses=("O conjunto pode influenciar o tempo.",))
        if papel == "editor":
            sintese = dados["historico"][-1][0]["conteudo"]
            return Edicao(texto=sintese["texto"] + " Hipótese a investigar: " +
                          sintese["hipoteses"][0], alteracoes=("Destacar hipótese",),
                          divergencias=())
        status = "Bloqueado" if self.cenario == "bloqueio" else "Aprovado"
        problemas = ()
        if corrigir:
            status = "Revisão necessária"
            problemas = (Achado(gravidade="Crítico", local="Conclusão",
                                 fundamento="F2 mostra B mais rápida", impacto="Generalização",
                                 acao="Separar resultados de X e Y"),)
        return Parecer(ref=ref, status=status, achados=problemas,
                       avaliacoes=tuple(Avaliacao(criterio=c, nota=1 if corrigir else 4,
                                                 justificativa="Nota simulada") for c in CRITERIOS),
                       limitacoes=("Parecer fictício",), justificativa="Cenário " + self.cenario)
