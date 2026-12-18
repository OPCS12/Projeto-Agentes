"""Intercepção de cada turno do SDK, inclusive retornos de ferramentas."""
from agents import Model

from .budget import BudgetBlocked, Usage, guarded_call
from .simulacao import Simulador
from .protecao import protegido


class ModeloMedido(Model):
    def __init__(self, modelo, ledger, run, papel, identificador, teto, reservar, tarifa):
        self.modelo = modelo
        self.ledger = ledger
        self.run = run
        self.papel = papel
        self.identificador = identificador
        self.teto = teto
        self.reservar = reservar
        self.tarifa = tarifa

    async def get_response(self, **kwargs):
        if not isinstance(self.modelo, Simulador):
            return await protegido(self, kwargs)
        self.reservar()
        return await guarded_call(
            self.ledger, run=self.run, agent=self.papel,
            model="simulacao",
            upper=Usage(self.teto.micros_usd, self.teto.tokens),
            invoke=lambda: self.modelo.get_response(**kwargs), extract_usage=lambda _: Usage(0, 0),
        )

    async def stream_response(self, **kwargs):
        raise BudgetBlocked("Streaming não autorizado")
