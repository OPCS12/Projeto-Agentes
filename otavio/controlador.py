"""Uma execução local por par projeto/tarefa. Nenhuma repetição automática."""
import json
import sqlite3
from contextlib import closing
from hashlib import sha256

from .contratos import Entrega, Referencia, Tarefa
from .fluxo import ETAPAS, Estado, Saldo, decidir
from .sdk import PERFIS, chamar, equipe
from .config import create_ledger, RUN
from .budget import Limit
from .simulacao import Simulador
from .budget import BudgetBlocked
from . import protecao
from .medicao import ModeloMedido


def chave_execucao(tarefa):
    return json.dumps([tarefa.projeto, tarefa.id], separators=(",", ":"))


async def executar(tarefa: Tarefa, banco, modelo, *, saldo: Saldo, teto: Saldo,
                   ciencia=None, ledger=None, tarifas=None):
    tarefa = Tarefa.model_validate_json(tarefa.model_dump_json())
    run = chave_execucao(tarefa)
    agentes = equipe(modelo, ciencia=ciencia, run=run)
    if not isinstance(modelo, Simulador):
        if protecao._piloto.get() != run or modelo is not None or ciencia is not None:
            raise BudgetBlocked("Pagamentos desativados ou configuração não autorizada")
        if ledger is not None:
            raise BudgetBlocked("Livro financeiro central obrigatório")
        for identificador, _ in PERFIS.values():
            preco = (tarifas or {}).get(identificador)
            if not isinstance(preco, protecao.Preco):
                raise BudgetBlocked("Tabela de preços incompleta")
            preco.validar(identificador)
        from pathlib import Path
        pasta = Path(__file__).resolve().parents[1] / ".otavio"
        pasta.mkdir(mode=0o700, exist_ok=True)
        ledger = create_ledger(pasta / "financeiro.sqlite3")
        ledger.run = Limit(min(saldo.micros_usd, RUN.cost), min(saldo.tokens, RUN.tokens), RUN.calls)
    if ledger is None:
        ledger = create_ledger(banco)
    estado = Estado()
    chave = (tarefa.projeto, tarefa.id)
    with closing(sqlite3.connect(banco)) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS execucoes(
                projeto TEXT, tarefa TEXT, entrada TEXT, estado TEXT, saldo TEXT,
                PRIMARY KEY(projeto,tarefa));
            CREATE TABLE IF NOT EXISTS eventos(
                projeto TEXT, tarefa TEXT, numero INTEGER, agente TEXT,
                versao INTEGER, prompt TEXT, situacao TEXT, resposta TEXT,
                tokens INTEGER, criado TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(projeto,tarefa,numero));
        """)
        with db:
            db.execute("INSERT INTO execucoes VALUES(?,?,?,?,?)",
                       (*chave, tarefa.model_dump_json(), estado.model_dump_json(),
                        saldo.model_dump_json()))
        def reservar():
            nonlocal saldo
            if not isinstance(modelo, Simulador):
                return  # O livro financeiro reserva cada turno pelo valor calculado.
            saldo = saldo.reservar(teto)
            with db:
                db.execute("UPDATE execucoes SET saldo=? WHERE projeto=? AND tarefa=?",
                           (saldo.model_dump_json(), *chave))

        for papel, agente in agentes.items():
            identificador = PERFIS[papel][0]
            agente.model = ModeloMedido(
                agente.model, ledger, run, papel, identificador, teto, reservar,
                (tarifas or {}).get(identificador),
            )

        numero = 0
        while estado.fase in ETAPAS:
            autor = estado.fase
            versao = 1 + sum(e.autor == autor for e, _ in estado.historico)
            ref = Referencia(projeto=tarefa.projeto, tarefa=tarefa.id,
                             entrega=autor, versao=versao)
            contexto = {"tarefa": tarefa.model_dump(), "ref": ref.model_dump(),
                        "historico": estado.model_dump()["historico"]}
            for nome in (autor, "revisor"):
                numero += 1
                agente = agentes[nome]
                digest = sha256(agente.instructions.encode()).hexdigest()
                with db:
                    db.execute("INSERT INTO eventos VALUES(?,?,?,?,?,?,'pendente',NULL,NULL,CURRENT_TIMESTAMP)",
                               (*chave, numero, nome, versao, digest))
                resposta = tokens = None
                try:
                    saida, tokens = await chamar(agente, json.dumps(contexto, ensure_ascii=False))
                    resposta = saida.model_dump_json()
                    if nome == autor:
                        entrega = Entrega(ref=ref, autor=autor, conteudo=saida)
                        contexto["entrega"] = entrega.model_dump()
                    else:
                        estado = decidir(tarefa, estado, entrega, saida, emissor=nome)
                    situacao = "entregue" if nome == autor else estado.fase
                except Exception as erro:
                    situacao = "falha:" + type(erro).__name__
                    estado = Estado(fase="bloqueado", historico=estado.historico)
                if modelo is None:
                    cobrancas = [r for r in ledger.summary() if r[1] == run]
                    saldo = Saldo(
                        tokens=max(0, ledger.run.tokens - sum(r[5] for r in cobrancas)),
                        micros_usd=max(0, ledger.run.cost - sum(r[4] for r in cobrancas)),
                    )
                with db:
                    db.execute("""UPDATE eventos SET situacao=?, resposta=?, tokens=?
                                  WHERE projeto=? AND tarefa=? AND numero=?""",
                               (situacao, resposta, tokens, *chave, numero))
                    db.execute("UPDATE execucoes SET estado=?,saldo=? WHERE projeto=? AND tarefa=?",
                               (estado.model_dump_json(), saldo.model_dump_json(), *chave))
                if estado.fase == "bloqueado":
                    return estado
        return estado
