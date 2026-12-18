"""Caminho preparatório para Responses em texto, desativado por padrão."""
from dataclasses import dataclass
from datetime import UTC, datetime

import httpx2
from agents import ModelResponse, Usage as SDKUsage
from openai import AsyncOpenAI

from .budget import BudgetBlocked, Tariff, guarded_call

from contextvars import ContextVar

_piloto = ContextVar("piloto", default=None)
PAGAMENTOS_ATIVOS = False


@dataclass(frozen=True)
class Preco:
    modelo: str
    tarifa: Tariff
    fonte: str
    validade: datetime

    def validar(self, modelo):
        if (self.modelo != modelo or not self.fonte.strip()
                or self.validade.tzinfo is None or self.validade <= datetime.now(UTC)
                or min(self.tarifa.input_million, self.tarifa.output_million) <= 0):
            raise BudgetBlocked("Tarifa inválida, expirada ou incompatível")


def calcular_uso(resposta, preco):
    uso = resposta.usage
    if (resposta.model != preco.modelo or uso is None or not uso.input_tokens
            or uso.total_tokens != uso.input_tokens + uso.output_tokens):
        raise BudgetBlocked("Modelo ou consumo não confirmado")
    if getattr(uso.input_tokens_details, "cache_write_tokens", 0):
        raise BudgetBlocked("Escrita de cache inesperada")
    if getattr(resposta, "service_tier", None) not in (None, "default"):
        raise BudgetBlocked("Modalidade de cobrança inesperada")
    cache = getattr(uso.input_tokens_details, "cached_tokens", 0)
    # Tokens de raciocínio já estão incluídos em output_tokens.
    return preco.tarifa.calculate(uso.input_tokens, uso.output_tokens, cached_tokens=cache)


async def enviar(cliente, medidor, parametros):
    """Único despacho para o endpoint de geração. A contagem não gera texto."""
    if not PAGAMENTOS_ATIVOS and _piloto.get() != medidor.run:
        raise BudgetBlocked("Pagamentos desativados")
    preco = medidor.tarifa
    preco.validar(medidor.identificador)
    if cliente.max_retries != 0:
        raise BudgetBlocked("Retentativas proibidas")
    if parametros.get("tools") or parametros.get("handoffs") or any(
        parametros.get(k) for k in ("previous_response_id", "conversation_id", "prompt")
    ):
        raise BudgetBlocked("Somente texto local sem ferramentas no piloto pago")
    schema = parametros["output_schema"]
    settings = parametros["model_settings"]
    limite = settings.max_tokens
    if type(limite) is not int or not 0 < limite <= medidor.teto.tokens:
        raise BudgetBlocked("Saída sem teto válido")
    corpo = dict(
        model=preco.modelo, input=parametros["input"],
        instructions=parametros["system_instructions"], reasoning=settings.reasoning,
        text={"format": {"type": "json_schema", "name": schema.name(),
                         "strict": True, "schema": schema.json_schema()}},
        truncation="disabled",
    )
    contagem = await cliente.responses.input_tokens.count(**corpo)
    entrada = contagem.input_tokens
    if type(entrada) is not int or entrada <= 0 or entrada > 272000 or entrada + limite > medidor.teto.tokens:
        raise BudgetBlocked("Entrada e saída excedem o limite de tokens")
    reserva = preco.tarifa.calculate(entrada, limite)
    if reserva.cost > medidor.teto.micros_usd:
        raise BudgetBlocked("Reserva monetária insuficiente")
    preco.validar(medidor.identificador)
    medidor.reservar()
    resposta = await guarded_call(
        medidor.ledger, run=medidor.run, agent=medidor.papel,
        model=preco.modelo, upper=reserva, exclusivo=True,
        invoke=lambda: cliente.responses.create(**corpo, max_output_tokens=limite,
                                                store=False, service_tier="default",
                                                prompt_cache_options={"mode": "explicit"}),
        extract_usage=lambda r: calcular_uso(r, preco),
    )
    if resposta.status != "completed":
        raise BudgetBlocked("Resposta incompleta, consumo registrado")
    uso = resposta.usage
    return ModelResponse(output=resposta.output, response_id=resposta.id,
                         usage=SDKUsage(requests=1, input_tokens=uso.input_tokens,
                                        output_tokens=uso.output_tokens, total_tokens=uso.total_tokens))


async def protegido(medidor, parametros):
    if not PAGAMENTOS_ATIVOS and _piloto.get() != medidor.run:
        raise BudgetBlocked("Pagamentos desativados")
    if medidor.modelo != medidor.identificador or not isinstance(medidor.tarifa, Preco):
        raise BudgetBlocked("Modelo ou tarifa não autorizado")
    medidor.tarifa.validar(medidor.identificador)
    async with httpx2.AsyncClient(follow_redirects=False, timeout=45) as http:
        async with AsyncOpenAI(base_url="https://api.openai.com/v1", max_retries=0,
                               http_client=http) as cliente:
            return await enviar(cliente, medidor, parametros)
