"""Núcleo de controle prévio de custos do Otávio (Python 3.11+).
Sem acesso à API: o adaptador de modelo deve passar um limite superior confiável.
Valores monetários internos em microunidades de USD (1 USD = 1_000_000).
"""
from dataclasses import dataclass
from datetime import datetime, UTC
from pathlib import Path
from decimal import Decimal, ROUND_CEILING
from contextlib import contextmanager
import sqlite3
import uuid


class BudgetBlocked(RuntimeError):
    pass


def usd(value: str) -> int:
    d = Decimal(value)
    if not d.is_finite() or d < 0:
        raise ValueError("Valor monetário inválido")
    return int((d * 1_000_000).to_integral_value(rounding=ROUND_CEILING))


@dataclass(frozen=True)
class Limit:
    cost: int
    tokens: int
    calls: int

    def __post_init__(self):
        if any(type(v) is not int or v <= 0 for v in (self.cost, self.tokens, self.calls)):
            raise ValueError("Limites devem ser inteiros positivos")


@dataclass(frozen=True)
class Usage:
    cost: int
    tokens: int

    def __post_init__(self):
        if any(type(v) is not int or v < 0 for v in (self.cost, self.tokens)):
            raise ValueError("Consumo inválido")


class Ledger:
    """Use o mesmo arquivo SQLite em todos os workers do MVP."""

    def __init__(self, path: str | Path, monthly: Limit, run: Limit, agents: dict[str, Limit]):
        self.path = str(path)
        self.monthly, self.run, self.agents = monthly, run, dict(agents)
        if self.path == ":memory:":
            raise ValueError("O banco deve ser persistente")
        with self.tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS charges (
                id TEXT PRIMARY KEY, month TEXT NOT NULL, run TEXT NOT NULL,
                agent TEXT NOT NULL, model TEXT NOT NULL, state TEXT NOT NULL,
                cost INTEGER NOT NULL, tokens INTEGER NOT NULL,
                reserved_cost INTEGER NOT NULL, reserved_tokens INTEGER NOT NULL,
                created_at TEXT NOT NULL, finished_at TEXT,
                note TEXT)""")
            db.execute("""CREATE INDEX IF NOT EXISTS charges_scope
                ON charges(month, run, agent, state)""")

    @contextmanager
    def tx(self):
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _check(db, where, args, cap, estimate, scope):
        c, t, n = db.execute(
            "SELECT COALESCE(SUM(cost),0), COALESCE(SUM(tokens),0), COUNT(*) "
            "FROM charges WHERE " + where, args
        ).fetchone()
        if c + estimate.cost > cap.cost or t + estimate.tokens > cap.tokens or n + 1 > cap.calls:
            raise BudgetBlocked(f"Limite excedido: {scope}")

    def reserve(self, run: str, agent: str, model: str, upper: Usage, *, exclusivo=False) -> str:
        """Reserve ANTES de cada tentativa paga; não reserve por Runner.run inteiro."""
        if agent not in self.agents or not run or not model or upper.cost <= 0 or upper.tokens <= 0:
            raise BudgetBlocked("Configuração ou teto de chamada inválido")
        now = datetime.now(UTC)
        month, stamp, key = now.strftime("%Y-%m"), now.isoformat(), uuid.uuid4().hex
        with self.tx() as db:
            if db.execute("SELECT 1 FROM charges WHERE state IN ('uncertain','overrun') LIMIT 1").fetchone():
                raise BudgetBlocked("Reconciliação de cobrança pendente")
            if exclusivo and db.execute("SELECT 1 FROM charges WHERE state='reserved' LIMIT 1").fetchone():
                raise BudgetBlocked("Reserva anterior pendente de reconciliação")
            self._check(db, "(month=? OR state='reserved')", (month,), self.monthly, upper, "mensal")
            self._check(db, "run=?", (run,), self.run, upper, "execução")
            self._check(db, "run=? AND agent=?", (run, agent), self.agents[agent], upper, agent)
            db.execute("INSERT INTO charges VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (key, month, run, agent, model, "reserved", upper.cost, upper.tokens,
                        upper.cost, upper.tokens, stamp, None, None))
        return key

    def settle(self, key: str, actual: Usage):
        """Registre consumo real confirmado; se o teto falhar, bloqueie o sistema."""
        overrun = False
        with self.tx() as db:
            row = db.execute("SELECT state,reserved_cost,reserved_tokens FROM charges WHERE id=?", (key,)).fetchone()
            if not row or row[0] not in ("reserved", "uncertain"):
                raise ValueError("Reserva inexistente ou já liquidada")
            overrun = actual.cost > row[1] or actual.tokens > row[2]
            db.execute("UPDATE charges SET state=?, cost=?, tokens=?, finished_at=? WHERE id=?",
                       ("overrun" if overrun else "settled", actual.cost, actual.tokens,
                        datetime.now(UTC).isoformat(), key))
        if overrun:
            raise BudgetBlocked("Consumo real acima da reserva: novas chamadas bloqueadas")

    def uncertain(self, key: str, note: str = "Consumo não confirmado"):
        """Timeout, erro de rede ou ausência de uso: nunca liberar a reserva."""
        with self.tx() as db:
            result = db.execute("UPDATE charges SET state='uncertain',note=? WHERE id=? AND state='reserved'",
                                (note, key))
            if result.rowcount != 1:
                raise ValueError("Reserva inválida")

    def summary(self):
        """Saldos por mês/execução/agente/estado, sem guardar prompts ou artigos."""
        with self.tx() as db:
            return db.execute("""SELECT month,run,agent,state,SUM(cost),SUM(tokens),COUNT(*)
                FROM charges GROUP BY month,run,agent,state ORDER BY month,run,agent,state""").fetchall()


async def guarded_call(ledger: Ledger, *, run: str, agent: str, model: str,
                       upper: Usage, invoke, extract_usage, exclusivo=False):
    """Ponto único de autorização. invoke deve fazer UMA tentativa, sem retry.
    extract_usage converte a resposta confirmada em Usage, incluindo todas as tarifas.
    """
    key = ledger.reserve(run, agent, model, upper, exclusivo=exclusivo)
    try:
        response = await invoke()
        actual = extract_usage(response)
        if not isinstance(actual, Usage):
            raise ValueError("Uso não confirmado")
    except BaseException:
        ledger.uncertain(key)
        raise
    ledger.settle(key, actual)
    return response

@dataclass(frozen=True)
class Tariff:
    """Preços em USD por milhão de tokens da modalidade de API autorizada.
    Use a maior tarifa aplicável à chamada na reserva, sem desconto de cache.
    """
    input_million: Decimal
    output_million: Decimal
    cached_million: Decimal

    def __post_init__(self):
        for rate in (self.input_million, self.output_million, self.cached_million):
            if not isinstance(rate, Decimal) or not rate.is_finite() or rate < 0:
                raise ValueError("Tarifa não verificada")
        if self.cached_million > self.input_million:
            raise ValueError("Use tarifa máxima de entrada na reserva")

    def calculate(self, input_tokens: int, output_tokens: int, *,
                  cached_tokens: int = 0, extra_micro_usd: int = 0) -> Usage:
        values = (input_tokens, output_tokens, cached_tokens, extra_micro_usd)
        if any(type(v) is not int or v < 0 for v in values) or cached_tokens > input_tokens:
            raise ValueError("Métricas de consumo inválidas")
        # USD/milhão de tokens × tokens = micro-USD.
        cost = ((input_tokens - cached_tokens) * self.input_million
                + cached_tokens * self.cached_million + output_tokens * self.output_million)
        return Usage(int(cost.to_integral_value(rounding=ROUND_CEILING)) + extra_micro_usd,
                     input_tokens + output_tokens)
