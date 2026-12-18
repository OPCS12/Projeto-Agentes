import argparse
import asyncio
from pathlib import Path

from .controlador import executar
from .fluxo import Saldo
from .simulacao import Simulador, exemplo


async def main():
    parser = argparse.ArgumentParser(description="Simulação local do Otávio")
    parser.add_argument("--cenario", choices=["normal", "correcao", "bloqueio"], default="normal")
    args = parser.parse_args()
    pasta = Path(".otavio")
    pasta.mkdir(mode=0o700, exist_ok=True)
    tarefa = exemplo()
    modelo = Simulador(args.cenario)
    estado = await executar(tarefa, pasta / "demo.sqlite3", modelo,
                            saldo=Saldo(tokens=180000, micros_usd=18000),
                            teto=Saldo(tokens=10000, micros_usd=1000))
    print("Simulação F1/F2", tarefa.id, estado.fase)
    for entrega, parecer in estado.historico:
        print(entrega.autor, entrega.ref.versao, parecer.status)
    if estado.fase == "concluido":
        print(estado.historico[-1][0].conteudo.texto)
    else:
        print("Intervenção humana necessária.")
        raise SystemExit(2)


if __name__ == "__main__":
    asyncio.run(main())
