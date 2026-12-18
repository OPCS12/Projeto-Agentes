"""Limites iniciais editáveis. Não inclui preços de modelos nem credenciais."""
from otavio.budget import Limit, Ledger, usd

MONTHLY = Limit(usd("5.00"), 5_000_000, 500)
RUN = Limit(usd("0.50"), 160_000, 18)
AGENTS = {
    "orientador": Limit(usd("0.10"), 40_000, 4),
    "pesquisador": Limit(usd("0.15"), 50_000, 5),
    "revisor": Limit(usd("0.20"), 55_000, 6),
    "editor": Limit(usd("0.05"), 15_000, 3),
}

def create_ledger(path="otavio_budget.sqlite3"):
    return Ledger(path, MONTHLY, RUN, AGENTS)
