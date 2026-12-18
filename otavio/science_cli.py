"""Teste manual de uma das cinco ferramentas, sem chamadas ao OpenAI."""
import argparse
import json
from otavio.science import ScienceGateway, ScienceError, OPERATIONS

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run",required=True,help="Identificador persistente definido pelo operador")
    p.add_argument("--agent",choices=["pesquisador","revisor"],required=True)
    p.add_argument("--db",default="otavio_science.sqlite3")
    p.add_argument("--contact",default="",help="E-mail de contato opcional para PubMed/Crossref")
    p.add_argument("operation",choices=OPERATIONS)
    p.add_argument("value",help="Consulta pública, DOI ou caminho do PDF autorizado pelo operador")
    p.add_argument("--limit",type=int,default=5)
    p.add_argument("--first-page",type=int,default=1)
    p.add_argument("--last-page",type=int,default=1)
    args=p.parse_args()
    gateway=ScienceGateway(args.db,contact=args.contact)
    bound=gateway.bind(args.run,args.agent)
    try:
        if args.operation=="pdf_read":
            gateway.register_pdf(args.run,"artigo",args.value)
            kwargs={"document_id":"artigo","first_page":args.first_page,"last_page":args.last_page}
        elif args.operation=="crossref_doi":
            kwargs={"doi":args.value}
        else:
            kwargs={"query":args.value,"limit":args.limit}
        result=bound.invoke(args.operation,**kwargs)
    except (ScienceError,OSError) as e:
        p.exit(2,f"Operação bloqueada/falhou: {e}\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["status"]=="ok" else 1

if __name__=="__main__":
    raise SystemExit(main())
