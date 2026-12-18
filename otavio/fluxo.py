"""Modelo de referência sem rede, banco ou chamadas a modelos."""
from typing import Literal

from pydantic import NonNegativeInt

from .contratos import Contrato, Edicao, Entrega, Parecer, Plano, Sintese, Tarefa

ETAPAS = {"orientador": Plano, "pesquisador": Sintese, "editor": Edicao}
DESTINOS = {"orientador": "pesquisador", "pesquisador": "editor", "editor": "concluido"}


class Estado(Contrato):
    fase: Literal["orientador", "pesquisador", "editor", "bloqueado", "concluido"] = "orientador"
    historico: tuple[tuple[Entrega, Parecer], ...] = ()


class Saldo(Contrato):
    tokens: NonNegativeInt
    micros_usd: NonNegativeInt

    def reservar(self, teto: "Saldo") -> "Saldo":
        if not teto.tokens or not teto.micros_usd:
            raise ValueError("Reserva sem teto positivo")
        if teto.tokens > self.tokens or teto.micros_usd > self.micros_usd:
            raise ValueError("Orçamento insuficiente")
        return Saldo(tokens=self.tokens - teto.tokens, micros_usd=self.micros_usd - teto.micros_usd)


def decidir(tarefa: Tarefa, estado: Estado, entrega: Entrega, parecer: Parecer,
            *, emissor: str) -> Estado:
    """O controlador fornece estado, tarefa e emissor confiáveis da mesma execução."""
    fase = estado.fase
    if emissor != "revisor" or fase not in ETAPAS or entrega.autor != fase:
        raise ValueError("Transição não autorizada")
    ref = entrega.ref
    if ref != parecer.ref or (ref.projeto, ref.tarefa) != (tarefa.projeto, tarefa.id):
        raise ValueError("Parecer fora de contexto")
    anteriores = [e for e, _ in estado.historico if e.autor == fase]
    if ref.versao != len(anteriores) + 1 or ref.versao > tarefa.tentativas:
        raise ValueError("Versão inválida")
    if anteriores and anteriores[-1].ref.entrega != ref.entrega:
        raise ValueError("Identificador alterado na correção")
    if any(e.autor != fase and e.ref.entrega == ref.entrega for e, _ in estado.historico):
        raise ValueError("Identificador já utilizado")
    corpo = entrega.conteudo
    if not isinstance(corpo, ETAPAS[fase]):
        raise ValueError("Conteúdo incompatível com a etapa")
    fontes = {f.id for f in tarefa.fontes}
    if isinstance(corpo, Sintese) and {e.fonte for e in corpo.evidencias} != fontes:
        raise ValueError("Cobertura de fontes inválida")
    destino = "bloqueado"
    if parecer.status == "Aprovado":
        if any(a.gravidade != "Sugestão" for a in parecer.achados):
            raise ValueError("Aprovação com pendência obrigatória")
        if isinstance(corpo, Edicao) and corpo.divergencias:
            raise ValueError("Divergência científica pendente")
        destino = DESTINOS[fase]
    elif parecer.status == "Revisão necessária" and ref.versao < tarefa.tentativas:
        destino = fase
    return Estado(fase=destino, historico=estado.historico + ((entrega, parecer),))
