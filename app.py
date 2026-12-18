"""Painel local do laboratório Otávio. Execute com streamlit run app.py."""
import os
from datetime import date
from math import sin
from pathlib import Path
from uuid import uuid4

import streamlit as st

from otavio.biblioteca import biblioteca as memoria_cientifica
from otavio.config import AGENTS, MONTHLY, RUN
from otavio.painel import consultar, exportar, historico, simular
from otavio.science import ScienceError, ScienceGateway
from otavio.simulacao import FONTES

st.set_page_config(page_title="Otávio · Laboratório", page_icon="🧬", layout="wide")
PASTA = Path(os.getenv("OTAVIO_PAINEL_DIR", ".otavio"))
PASTA.mkdir(mode=0o700, exist_ok=True)
BANCO = PASTA / "painel.sqlite3"
BASES = {"PubMed": "pubmed_search", "Europe PMC": "europe_pmc_search",
         "Crossref": "crossref_doi", "OpenAlex": "openalex_search", "PDF local": "pdf_read"}
CENARIOS = {"Aprovação direta": "normal", "Correção científica": "correcao",
            "Bloqueio imediato": "bloqueio"}
ss = st.session_state
ss.setdefault("run", uuid4().hex)
ss.setdefault("colecao", [])


def moeda(micro):
    return f"US$ {micro/1e6:.2f}".replace(".", ",")


def cabecalho():
    pontos = []
    for i in range(47):
        x = i * 10
        y = 47 * sin(i / 4.5)
        pontos.append(f'<path d="M{x} {66+y}V{66-y}" stroke="#85cbb3" opacity=".48"/>')
        for sinal, cor in [(1, "#cbf789"), (-1, "#81e0c8")]:
            pontos.append(f'<circle cx="{x}" cy="{66+y*sinal}" r="3.4" fill="{cor}"/>')
    st.html("""
    <style>
    .stMainBlockContainer{max-width:1190px;padding-top:3.8rem;padding-bottom:4rem}
    .ot-top{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}
    .ot-top strong{font: bold 31px Georgia;color:#104638;letter-spacing:-1px}
    .ot-tag{background:#e0eee6;border-radius:24px;padding:7px 13px;font-size:13px;color:#146047}
    .ot-banner{position:relative;overflow:hidden;border-radius:18px;padding:30px 34px;
    background:linear-gradient(110deg,#103e36,#106852);color:white}
    .ot-banner small{color:#cbf789;font:bold 11px monospace;letter-spacing:2px}
    .ot-banner h1{color:white;font:normal clamp(29px,4vw,46px) Georgia;padding:9px 0}
    .ot-banner svg{position:absolute;width:41%;top:5%;right:-1%;height:90%;transform:rotate(-12deg)}
    .ot-banner span{font-size:15px;color:#cce6de}
    [data-testid="stVerticalBlockBorderWrapper"],[data-testid="stVerticalBlock"][data-border="true"]{
    background:white;border-color:#dde6df;border-radius:15px}
    [data-baseweb="tab-list"]{gap:24px}
    [data-baseweb="tab"]{height:52px}
    @media(max-width:850px){.ot-banner svg{display:none}.ot-banner{padding:22px}
    [data-baseweb="tab-list"]{gap:12px}}
    </style>
    <div class="ot-top"><strong>Otávio</strong><span class="ot-tag">● &nbsp; GPT desativado</span></div>
    <div class="ot-banner"><small>BIOINFORMÁTICA &nbsp; / &nbsp; LABORATÓRIO VIRTUAL</small>
    <h1>Espaço de pesquisa</h1><span>Organize o estudo, consulte fontes e acompanhe a revisão.</span>
    <svg aria-hidden="true" viewBox="-6 0 474 132">""" + "".join(pontos) + "</svg></div>")


def protocolo():
    esquerda, direita = st.columns([1.8, 1], gap="large")
    with esquerda, st.container(border=True):
        st.subheader("Protocolo de pesquisa")
        st.caption("Na aba Memória, salve o protocolo e os anexos para retomar o trabalho.")
        titulo = st.text_input("Título do estudo", placeholder="Ex. Reprodutibilidade em bioinformática", max_chars=160, key="titulo")
        pergunta = st.text_area("Pergunta científica", placeholder="O que você deseja investigar?", height=108, key="pergunta")
        a, b = st.columns(2)
        periodo = a.slider("Período da literatura", 1900, date.today().year, (2020, date.today().year), key="periodo")
        artigos = b.number_input("Meta de artigos", 1, 100, 15, key="meta_artigos")
        valor = st.number_input("Orçamento planejado (US$)", 0.01, RUN.cost/1e6, RUN.cost/1e6, 0.01, key="orcamento_usd")
        dados = dict(titulo=titulo.strip(), pergunta=pergunta.strip(), periodo=periodo,
                     meta_artigos=artigos, orcamento_usd=valor, consultas=ss.colecao)
        st.download_button("Exportar protocolo e fontes", exportar(dados), "protocolo.json",
                           "application/json", type="primary", icon=":material/download:",
                           disabled=not (titulo.strip() and pergunta.strip()))
        st.caption("O protocolo é para planejamento. A simulação usa apenas o exemplo fictício.")
    with direita:
        with st.container(border=True):
            st.subheader("Limites do projeto")
            col, outra = st.columns(2)
            col.metric("Por pesquisa", moeda(RUN.cost))
            outra.metric("Por mês", moeda(MONTHLY.cost))
            st.progress(valor * 1e6 / RUN.cost, text=f"{valor * 1e6 / RUN.cost:.0%} do teto por pesquisa")
            st.caption("Sem cobrança de GPT. O custo real depende de tarifas verificadas.")
        with st.container(border=True):
            st.subheader("Equipe científica")
            for nome, papel in [("Orientador", "Estratégia"), ("Pesquisador", "Evidências"),
                                ("Revisor", "Validação"), ("Editor", "Comunicação")]:
                a, b = st.columns([1.6, 1])
                a.markdown(f"**{nome}**  \n{papel}")
                b.write(moeda(AGENTS[nome.lower()].cost))
            st.caption("Tetos individuais por pesquisa")


    return dados


def fontes():
    st.subheader("Consulta de fontes")
    st.caption("Consultas independentes do GPT. Use termos públicos e PDFs confiáveis.")
    a, b = st.columns(2)
    base = a.selectbox("Fonte", list(BASES))
    agente = b.selectbox("Responsável pela consulta", ["Pesquisador", "Revisor"])
    pdf = base == "PDF local"
    arquivo = None
    inicio = fim = limite = 1
    valor = ""
    if pdf:
        arquivo = st.file_uploader("PDF de até 20 MiB · Sem OCR", type="pdf")
        a, b = st.columns(2)
        inicio = a.number_input("Página inicial", min_value=1)
        fim = inicio + b.number_input("Quantidade de páginas", 1, 5, 1) - 1
    else:
        valor = st.text_input("DOI" if base == "Crossref" else "Consulta pública", key=base, max_chars=500)
        if base != "Crossref":
            limite = st.slider("Resultados por consulta", 1, 10, 5)
        st.caption(f"A consulta será enviada a {base}. O acesso depende da rede do ambiente.")
    if st.button("Ler PDF" if pdf else "Consultar base", type="primary", icon=":material/search:",
                 disabled=not (arquivo if pdf else valor.strip())):
        try:
            with st.spinner("Consultando a fonte…"):
                resultado = consultar(ScienceGateway(PASTA / "fontes.sqlite3"), ss.run,
                                      agente.lower(), BASES[base], valor, limite,
                                      arquivo.getvalue() if arquivo else None, inicio, fim)
            ss.ultima = dict(base=base, consulta=arquivo.name if arquivo else valor, resultado=resultado)
        except (ScienceError, ValueError, OSError) as exc:
            ss.pop("ultima", None)
            st.error(str(exc))
    if "ultima" in ss:
        item = ss.ultima
        r = item["resultado"]
        st.text(f"Última consulta · {item['base']} · {item['consulta']}")
        if r["status"] == "error":
            st.error(r.get("note", "Não foi possível confirmar o resultado."))
        elif not r["records"]:
            st.info("Nenhum registro localizado nesta fonte.")
        else:
            if r["status"] == "partial":
                st.warning("Resposta parcial. Verifique os registros ausentes.")
            for row in r["records"]:
                with st.container(border=True):
                    st.text(row.get("title") or row["identifier"])
                    trecho = row.get("content") or row.get("abstract") or {}
                    if trecho.get("text"):
                        st.text(trecho["text"])
                    if trecho.get("truncated"):
                        st.caption("Trecho abreviado.")
                    if row.get("needs_ocr_or_visual_review"):
                        st.warning("Página sem texto extraível. Confira o original.")
                    st.json(row, expanded=False)
            if st.button("Anexar consulta ao protocolo", disabled=item in ss.colecao):
                ss.colecao.append(item)
                st.rerun()
    st.caption(f"Consultas anexadas ao protocolo nesta sessão: {len(ss.colecao)}")
    if ss.colecao and st.button("Limpar anexos do protocolo"):
        ss.colecao.clear()
        st.rerun()


def laboratorio():
    st.subheader("Simulação dos quatro agentes")
    st.write("**A ferramenta A é sempre mais rápida que B?**")
    for fonte in FONTES:
        st.write(f"{fonte.id} · {fonte.trecho}")
    st.caption("Respostas predefinidas · Dados fictícios · Custo GPT de US$ 0,00")
    a, b = st.columns(2)
    caso = a.selectbox("Cenário", list(CENARIOS))
    tentativas = b.number_input("Tentativas por etapa", 1, 3, 3)
    if st.button("Executar simulação", type="primary", icon=":material/play_arrow:"):
        with st.spinner("Executando os agentes e conferindo os pareceres…"):
            ss.execucao = simular(BANCO, CENARIOS[caso], tentativas)
    registros = historico(BANCO)
    if not registros:
        st.info("Execute uma simulação para ver o histórico de revisões.")
        return
    st.subheader("Histórico local")
    chave = st.selectbox("Últimas 50 simulações", list(registros), key="execucao",
                         format_func=lambda k: f"{registros[k][1]} UTC · {k[:8]}")
    estado, _, chamadas = registros[chave]
    if estado.fase == "concluido":
        st.success(f"Concluída · {chamadas} chamadas simuladas")
        st.write(estado.historico[-1][0].conteudo.texto)
    elif estado.fase == "bloqueado":
        st.warning(f"Bloqueada · {chamadas} chamadas · Intervenção humana necessária")
    else:
        st.info(f"Etapa pendente · {estado.fase}")
    for entrega, parecer in estado.historico:
        with st.expander(f"{entrega.autor.title()} · v{entrega.ref.versao} · {parecer.status}"):
            st.write("**Revisor** · " + parecer.justificativa)
            for achado in parecer.achados:
                st.warning(f"{achado.gravidade} · {achado.fundamento} · {achado.acao}")
            st.table([a.model_dump() for a in parecer.avaliacoes])
            st.json(entrega.model_dump(), expanded=False)
    st.download_button("Baixar histórico e pareceres", exportar(dict(simulacao=True, id=chave,
                       chamadas=chamadas, estado=estado.model_dump())), f"otavio-{chave[:8]}.json",
                       "application/json", icon=":material/download:")


cabecalho()
projeto, biblioteca, demo, memoria = st.tabs(["Pesquisa", "Fontes científicas", "Simulação e histórico", "Memória"])
with projeto:
    dados = protocolo()
with biblioteca:
    fontes()
with demo:
    laboratorio()
with memoria:
    memoria_cientifica(PASTA, BANCO, dados)
