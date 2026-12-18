"""Tabela Standard, contexto curto. Valores em USD por milhão de tokens."""
from datetime import UTC, datetime
from decimal import Decimal

from .budget import Tariff
from .protecao import Preco

FONTE = "https://developers.openai.com/api/docs/pricing/"
CONSULTA = "2026-12-18"
VALIDADE = datetime(2027, 1, 17, tzinfo=UTC)
TARIFAS = {
    nome: Preco(nome, Tariff(*map(Decimal, valores)), FONTE, VALIDADE)
    for nome, valores in {
        "gpt-6.2-sol": ("2", "10", "0.10"),
        "gpt-6.1-terra": ("1", "5", "0.05"),
    }.items()
}
