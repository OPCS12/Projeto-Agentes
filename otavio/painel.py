"""Operações locais do painel. A execução é sempre a demonstração F1/F2."""
import asyncio
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from .controlador import executar
from .fluxo import Saldo, Estado
from .simulacao import Simulador, exemplo


def simular(banco, cenario, tentativas):
    tarefa = exemplo().model_copy(update={"tentativas": tentativas})
    asyncio.run(executar(tarefa, banco, Simulador(cenario),
                        saldo=Saldo(tokens=160000, micros_usd=18000),
                        teto=Saldo(tokens=10000, micros_usd=1000)))
    return tarefa.id


def historico(banco):
    if not banco.exists():
        return {}
    with closing(sqlite3.connect(banco)) as db:
        rows = db.execute("""
            SELECT e.tarefa, e.estado, min(v.criado), count(v.numero)
            FROM execucoes e JOIN eventos v USING(projeto,tarefa)
            WHERE e.projeto='demonstracao'
            GROUP BY e.rowid ORDER BY e.rowid DESC LIMIT 50
        """)
        return {i: (Estado.model_validate_json(s), data, n) for i, s, data, n in rows}


def consultar(gateway, run, agente, op, valor, limite, arquivo, inicio, fim):
    bound = gateway.bind(run, agente)
    if op == "pdf_read":
        if not arquivo or len(arquivo) > 20 * 1024**2:
            raise ValueError("Escolha um PDF de até 20 MiB.")
        with TemporaryDirectory() as pasta:
            path = Path(pasta) / "artigo.pdf"
            path.write_bytes(arquivo)
            gateway.register_pdf(run, "artigo", path)
        return bound.invoke(op, document_id="artigo", first_page=inicio, last_page=fim)
    if op == "crossref_doi":
        return bound.invoke(op, doi=valor.strip())
    return bound.invoke(op, query=valor.strip(), limit=limite)


def exportar(dados):
    return json.dumps(dados, ensure_ascii=False, indent=2)
