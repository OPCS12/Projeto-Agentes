"""Piloto supervisionado a partir de uma versão salva do protocolo."""
import argparse
import asyncio
import os
from pathlib import Path

from . import protecao
from .budget import BudgetBlocked, usd
from .config import RUN, create_ledger
from .contratos import CRITERIOS, Avaliacao, Edicao, Evidencia, Parecer, Plano, Sintese
from .controlador import chave_execucao, executar
from .fluxo import Saldo
from .memoria import Memoria
from .simulacao import Simulador
from .tarifas import TARIFAS, CONSULTA


class EnsaioLocal(Simulador):
    """Verifica o transporte de trechos públicos sem alegar avaliação científica."""

    def validar(self, dados):
        if not dados["tarefa"]["fontes"]:
            raise ValueError("Sem fontes")

    def gerar(self, papel, ref, dados):
        tarefa = dados["tarefa"]
        fontes = tarefa["fontes"]
        texto = "\n".join(f"[{f['id']}] {f['trecho']}" for f in fontes)
        if papel == "orientador":
            return Plano(estrategia=tarefa["objetivo"], hipoteses=(),
                         viabilidade="Extração local limitada ao corpus salvo",
                         delegacoes=("Conferir as citações", "Organizar as fontes"))
        if papel == "pesquisador":
            return Sintese(texto=texto, hipoteses=(), evidencias=tuple(
                Evidencia(fonte=f["id"], afirmacao=f["trecho"], limitacoes="Trecho parcial")
                for f in fontes))
        if papel == "editor":
            return Edicao(texto=dados["historico"][-1][0]["conteudo"]["texto"],
                          alteracoes=(), divergencias=())
        conteudo = dados["entrega"]["conteudo"]
        ok = (conteudo.get("estrategia") == tarefa["objetivo"] if ref.entrega == "orientador"
              else conteudo.get("texto") == texto)
        return Parecer(ref=ref, status="Aprovado" if ok else "Bloqueado", achados=(),
                       limitacoes=("Sem avaliação científica ou interpretação por GPT",),
                       justificativa="Teste automático de fidelidade textual",
                       avaliacoes=tuple(Avaliacao(criterio=c, nota=(5 if ok else 0)
                           if c == "Coerência" else None, justificativa="Ensaio técnico local")
                           for c in CRITERIOS))


async def rodar(pasta, chave, termos, *, pago=False):
    memoria = Memoria(pasta / "memoria.sqlite3")
    dados = memoria.abrir(chave)
    contexto = memoria.tarefa(chave, termos)
    tarefa = contexto.model_copy(update={
        "objetivo": dados["pergunta"],
        "escopo": f"{contexto.escopo}. Estudo {dados['titulo']}. Busca: {termos}. "
                  "Somente o corpus fornecido. Não alegar revisão exaustiva.",
    })
    limite = min(RUN.cost, usd(str(dados["orcamento_usd"])))
    if limite <= 0:
        raise BudgetBlocked("Protocolo sem orçamento")
    run = chave_execucao(tarefa)
    if pago:
        if not os.getenv("OPENAI_API_KEY"):
            raise BudgetBlocked("OPENAI_API_KEY ausente")
        for preco in TARIFAS.values():
            preco.validar(preco.modelo)
    banco = pasta / ("piloto.sqlite3" if pago else "ensaio.sqlite3")
    token = protecao._piloto.set(run if pago else None)
    try:
        estado = await executar(tarefa, banco, None if pago else EnsaioLocal(),
                                saldo=Saldo(tokens=RUN.tokens, micros_usd=limite),
                                teto=Saldo(tokens=15000, micros_usd=75000 if pago else 1000),
                                tarifas=TARIFAS)
    finally:
        protecao._piloto.reset(token)
    livro = create_ledger(Path(__file__).resolve().parents[1] / ".otavio/financeiro.sqlite3"
                          if pago else banco)
    custos = [dict(agente=a, estado=s, micro_usd=c, tokens=t, chamadas=n)
              for _, r, a, s, c, t, n in livro.summary() if r == run]
    registro = dict(simulacao=not pago, tarefa=tarefa.model_dump(), estado=estado.model_dump(),
                    custos=custos, teto_micro_usd=limite, tabela=CONSULTA if pago else None)
    memoria.registrar(chave, "Piloto GPT" if pago else "Ensaio local", registro)
    return registro


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projeto")
    parser.add_argument("versao", type=int)
    parser.add_argument("termos")
    parser.add_argument("--autorizar-envio-e-custo", action="store_true")
    args = parser.parse_args()
    pasta = Path(os.getenv("OTAVIO_PAINEL_DIR", ".otavio"))
    try:
        resultado = asyncio.run(rodar(pasta, (args.projeto, args.versao), args.termos,
                                      pago=args.autorizar_envio_e_custo))
    except (ValueError, BudgetBlocked) as erro:
        parser.error(str(erro))
    print(resultado["tarefa"]["id"], resultado["estado"]["fase"], resultado["custos"])
    return 0 if resultado["estado"]["fase"] == "concluido" else 2


if __name__ == "__main__":
    raise SystemExit(main())
