"""Interface da memória científica no Streamlit."""
import asyncio

import streamlit as st

from .piloto import rodar

from .memoria import TIPOS, Memoria, serializar, sintetizar, validar_referencia
from .painel import exportar, resumo_execucao
from .science import ScienceError, ScienceGateway


def carregar(dados, chave):
    ss = st.session_state
    ss.ativo = chave
    ss.colecao = dados.get("consultas", [])
    ss.pop("ultima", None)
    for campo in ("titulo", "pergunta", "periodo", "meta_artigos", "orcamento_usd"):
        if campo in dados:
            ss[campo] = tuple(dados[campo]) if campo == "periodo" else dados[campo]
        else:
            ss.pop(campo, None)


def biblioteca(pasta, banco, dados):
    m = Memoria(pasta / "memoria.sqlite3")
    ss = st.session_state
    chave = ss.get("ativo")
    projetos = m.projetos()
    st.subheader("Memória científica")
    st.caption("Uso privado · Salve uma versão para pesquisar os trechos anexados. "
               "Abrir outro projeto ou iniciar um novo substitui o rascunho atual.")
    if projetos:
        escolhido = st.selectbox("Projetos salvos", list(projetos),
                                 format_func=lambda k: f"{projetos[k][0]} · {k[:8]}")
        destino = (escolhido, projetos[escolhido][1])
        st.button("Abrir última versão", on_click=carregar, args=(m.abrir(destino), destino))
    if chave:
        st.text(f"Em edição · {projetos[chave[0]][0]} · v{chave[1]} · {chave[0][:8]}")
    a, b = st.columns(2)
    if a.button("Salvar nova versão" if chave else "Salvar projeto", type="primary"):
        try:
            ss.ativo = m.salvar(dados, *(chave or ()))
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))
    b.button("Novo projeto", on_click=carregar, args=({}, None))
    if not chave:
        st.info("Preencha título e pergunta na aba Pesquisa e salve aqui.")
        return
    if serializar(m.abrir(chave)) != serializar(dados):
        st.warning("Alterações ainda não salvas. A biblioteca usa a versão salva.")
    identificar = f"{chave[0]}-{chave[1]}"
    fontes = m.fontes(chave)
    st.write(f"**{len(fontes)} registros bibliográficos ou páginas nesta versão**")
    if fontes:
        ref = st.selectbox("Registro da biblioteca", list(fontes), key="fonte"+identificar,
                           format_func=lambda k: f"{k} · {fontes[k].get('title') or fontes[k]['identifier']}")
        registro = fontes[ref]
        st.json(registro, expanded=False)
        if registro.get("doi") and st.button("Conferir DOI e título no Crossref"):
            try:
                gateway = ScienceGateway(pasta / "fontes.sqlite3")
                resultado = gateway.bind(ss.run, "revisor").invoke("crossref_doi", doi=registro["doi"])
                status = validar_referencia(registro, resultado)
                m.registrar(chave, "Validação DOI", dict(status=status, resposta=resultado), ref)
                st.text(status)
                st.caption("A conferência bibliográfica não comprova a interpretação científica.")
            except ScienceError as erro:
                st.error(str(erro))
    st.subheader("Recuperar evidências")
    busca = st.text_input("Termos nos resumos ou páginas anexadas", key="q"+identificar, max_chars=500)
    if st.button("Gerar síntese extrativa", disabled=not busca.strip()):
        try:
            rascunho = sintetizar(m.tarefa(chave, busca))
            m.registrar(chave, "Síntese extrativa", rascunho)
            st.success("Rascunho registrado no diário. Confira as citações antes de usá-las.")
        except ValueError as erro:
            st.warning(str(erro))
    st.caption("O ensaio usa a pergunta salva e até cinco trechos dos termos acima. "
               "Confere a transferência de citações, sem julgamento científico ou envio ao GPT.")
    if st.button("Ensaiar protocolo com quatro agentes", disabled=not busca.strip()):
        try:
            registro = asyncio.run(rodar(pasta, chave, busca))
            if registro["estado"]["fase"] == "concluido":
                st.success("Ensaio local concluído. Resultado arquivado no diário.")
            else:
                st.warning("Ensaio bloqueado. Consulte o diário.")
        except ValueError as erro:
            st.warning(str(erro))
    st.subheader("Diário do projeto")
    tipo = st.selectbox("Categoria", TIPOS)
    vinculo = st.selectbox("Fonte vinculada", [None, *fontes], key="vinculo"+identificar,
                           format_func=lambda x: x or "Sem vínculo")
    with st.form("nota"+identificar+tipo, clear_on_submit=False):
        nota = st.text_area("Registro científico")
        citacao = st.text_area("Citação literal da fonte") if tipo == "Evidência" else ""
        if st.form_submit_button("Registrar anotação"):
            try:
                m.registrar(chave, tipo, dict(texto=nota, citacao=citacao), vinculo)
                st.success("Anotação registrada.")
            except ValueError as erro:
                st.error(str(erro))
    if ss.get("execucao") and st.button("Arquivar simulação selecionada e custos"):
        m.registrar(chave, "Simulação F1/F2", resumo_execucao(banco, ss.execucao))
    arquivo = m.exportar(chave[0])
    rascunhos = {r["id"]: r["dados"]["pergunta"] for r in arquivo["registros"]
                 if r["tipo"] == "Síntese extrativa" and r["versao"] == chave[1]}
    if rascunhos:
        with st.expander("Registrar parecer humano sobre uma síntese"):
            alvo = st.selectbox("Rascunho", list(rascunhos),
                                format_func=lambda n: f"#{n} · {rascunhos[n]}")
            situacao = st.radio("Avaliação humana", ["Revisão necessária", "Bloqueado", "Aprovado"],
                                key=f"avaliacao{alvo}")
            justificativa = st.text_area("Justificativa do parecer", key=f"justificativa{alvo}")
            if st.button("Registrar parecer"):
                try:
                    m.revisar(chave, alvo, situacao, justificativa)
                    st.rerun()
                except ValueError as erro:
                    st.error(str(erro))
    for item in reversed(arquivo["registros"]):
        titulo = f"#{item['id']} · v{item['versao']} · {item['tipo']} · {item['ref'] or ''} · {item['criado']} UTC"
        with st.expander(titulo, expanded=item["tipo"] == "Síntese extrativa" and item == arquivo["registros"][-1]):
            if item["tipo"] in ("Ensaio local", "Piloto GPT"):
                registro = item["dados"]
                if registro["simulacao"]:
                    st.caption("Teste técnico sem avaliação científica.")
                if registro["estado"]["fase"] == "concluido":
                    st.text(registro["estado"]["historico"][-1][0]["conteudo"]["texto"])
                st.json(registro, expanded=False)
            elif item["tipo"] == "Síntese extrativa":
                st.text(item["dados"]["pergunta"])
                for linha in item["dados"]["trechos"]:
                    st.text(linha["citacao"])
                    st.caption(linha["fonte"] + " · " + linha["local"])
            else:
                st.json(item["dados"])
    with st.expander("Versões anteriores e fontes"):
        st.json(arquivo["protocolos"], expanded=False)
    st.download_button("Exportar memória completa", exportar(arquivo),
                       f"memoria-{chave[0][:8]}.json", "application/json")
