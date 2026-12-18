"""Adaptador opcional para o OpenAI Agents SDK (não inicializa modelos)."""
import asyncio
import json
from otavio.science import ScienceError

def make_tools(bound):
    from agents import function_tool
    async def invoke(op, **kwargs):
        try:
            result = await asyncio.to_thread(bound.invoke, op, **kwargs)
        except ScienceError as e:
            result = {"status":"blocked","records":[],"note":str(e)}
        return json.dumps(result, ensure_ascii=False)
    async def pubmed_search(query: str, limit: int = 5) -> str:
        """Pesquisa biomédica pública no PubMed; retorna PMID, DOI, título e resumo."""
        return await invoke("pubmed_search",query=query,limit=limit)
    async def europe_pmc_search(query: str, limit: int = 5) -> str:
        """Pesquisa na Europe PMC; retorna metadados, resumo e identificador PMCID."""
        return await invoke("europe_pmc_search",query=query,limit=limit)
    async def crossref_doi(doi: str) -> str:
        """Confere DOI e retorna metadados registrados; não valida a conclusão científica."""
        return await invoke("crossref_doi",doi=doi)
    async def openalex_search(query: str, limit: int = 5) -> str:
        """Busca trabalhos no OpenAlex; retorna dados bibliométricos e sinal de retratação."""
        return await invoke("openalex_search",query=query,limit=limit)
    async def pdf_read(document_id: str, first_page: int = 1, last_page: int = 1) -> str:
        """Lê texto de até cinco páginas de um documento autorizado, sem OCR."""
        return await invoke("pdf_read",document_id=document_id,first_page=first_page,last_page=last_page)
    functions = [pubmed_search,europe_pmc_search,crossref_doi,openalex_search,pdf_read]
    return [function_tool(f,use_docstring_info=False,description_override=f.__doc__) for f in functions if f.__name__ in bound.available]
