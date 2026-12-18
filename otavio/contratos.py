"""Contratos locais da especificação. Identidade e autorização vêm do controlador."""
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, StringConstraints, model_validator

Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Autor = Literal["orientador", "pesquisador", "editor"]
CRITERIOS = (
    "Precisão científica", "Originalidade", "Relevância científica",
    "Rigor metodológico", "Validade estatística", "Reprodutibilidade",
    "Fundamentação", "Coerência", "Generalização", "Robustez",
)


class Contrato(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class Fonte(Contrato):
    id: Texto
    local: Texto
    trecho: Texto


class Tarefa(Contrato):
    projeto: Texto
    id: Texto
    objetivo: Texto
    escopo: Texto
    fontes: tuple[Fonte, ...] = Field(min_length=1)
    tentativas: PositiveInt = 3

    @model_validator(mode="after")
    def fontes_unicas(self) -> Self:
        if len({f.id for f in self.fontes}) != len(self.fontes):
            raise ValueError("Fonte ambígua")
        return self


class Referencia(Contrato):
    projeto: Texto
    tarefa: Texto
    entrega: Texto
    versao: PositiveInt


class Plano(Contrato):
    estrategia: Texto
    hipoteses: tuple[Texto, ...]
    viabilidade: Texto
    delegacoes: tuple[Texto, ...] = Field(min_length=1)


class Evidencia(Contrato):
    fonte: Texto
    afirmacao: Texto
    limitacoes: Texto


class Sintese(Contrato):
    texto: Texto
    evidencias: tuple[Evidencia, ...] = Field(min_length=1)
    hipoteses: tuple[Texto, ...]


class Edicao(Contrato):
    texto: Texto
    alteracoes: tuple[Texto, ...]
    divergencias: tuple[Texto, ...]


class Entrega(Contrato):
    ref: Referencia
    autor: Autor
    conteudo: Plano | Sintese | Edicao


class Avaliacao(Contrato):
    criterio: Texto
    nota: Annotated[int, Field(ge=0, le=5)] | None
    justificativa: Texto


class Achado(Contrato):
    gravidade: Literal["Crítico", "Major", "Minor", "Sugestão"]
    local: Texto
    fundamento: Texto
    impacto: Texto
    acao: Texto


class Parecer(Contrato):
    ref: Referencia
    status: Literal["Aprovado", "Revisão necessária", "Bloqueado"]
    avaliacoes: tuple[Avaliacao, ...]
    achados: tuple[Achado, ...]
    limitacoes: tuple[Texto, ...]
    justificativa: Texto

    @model_validator(mode="after")
    def conferir(self) -> Self:
        if sorted(a.criterio for a in self.avaliacoes) != sorted(CRITERIOS):
            raise ValueError("Cada critério deve aparecer uma vez")
        if self.status == "Aprovado" and not any(a.nota is not None for a in self.avaliacoes):
            raise ValueError("Aprovação sem avaliação aplicável")
        return self
