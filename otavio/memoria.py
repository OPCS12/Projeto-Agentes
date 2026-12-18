"""Arquivo científico local, isolado por projeto e versão do protocolo."""
import json
import re
import sqlite3
import unicodedata
from contextlib import closing, contextmanager
from uuid import uuid4

from .contratos import Fonte, Tarefa
from .science import normalize_doi

TIPOS = ("Hipótese", "Lacuna", "Decisão", "Evidência", "Experimento")


def serializar(valor):
    return json.dumps(valor, ensure_ascii=False, sort_keys=True, allow_nan=False)


def normalizar(titulo):
    texto = unicodedata.normalize("NFKD", titulo or "").casefold()
    return "".join(c for c in texto if c.isalnum())


def validar_referencia(registro, resposta):
    """Confere identidade bibliográfica. A interpretação exige revisão independente."""
    if resposta["status"] != "ok" or len(resposta["records"]) != 1:
        return "Não confirmada"
    externo = resposta["records"][0]
    if externo.get("source") != "crossref":
        return "Não confirmada"
    if normalize_doi(externo["doi"]) != normalize_doi(registro["doi"]):
        return "DOI divergente"
    titulo = normalizar(registro.get("title"))
    outro = normalizar(externo.get("title"))
    if not titulo or not outro:
        return "Título ausente"
    return "DOI e título conferidos" if titulo == outro else "Título divergente"


def trechos(registro):
    campo = registro.get("content") or registro.get("abstract") or {}
    texto = campo.get("text", "").strip()
    if not texto:
        return
    for frase in re.finditer(r"\S.*?(?:[.!?](?=\s|$)|(?=\n|$))", texto):
        if campo.get("truncated") and frase.end() == len(texto) and texto[-1] not in ".!?":
            continue
        yield frase.start(), frase.group()




class Memoria:
    def __init__(self, caminho):
        self.caminho = caminho
        with self.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS protocolos(
                  projeto TEXT, versao INTEGER, criado TEXT DEFAULT CURRENT_TIMESTAMP,
                  dados TEXT NOT NULL, PRIMARY KEY(projeto,versao));
                CREATE TABLE IF NOT EXISTS fontes(
                  projeto TEXT, versao INTEGER, ref TEXT, dados TEXT NOT NULL,
                  PRIMARY KEY(projeto,versao,ref),
                  FOREIGN KEY(projeto,versao) REFERENCES protocolos);
                CREATE VIRTUAL TABLE IF NOT EXISTS busca USING fts5(
                  projeto UNINDEXED, versao UNINDEXED, ref UNINDEXED,
                  inicio UNINDEXED, titulo, texto, tokenize='unicode61 remove_diacritics 2');
                CREATE TABLE IF NOT EXISTS registros(
                  id INTEGER PRIMARY KEY, projeto TEXT, versao INTEGER, ref TEXT,
                  tipo TEXT, dados TEXT, criado TEXT DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY(projeto,versao) REFERENCES protocolos,
                  FOREIGN KEY(projeto,versao,ref) REFERENCES fontes);
            """)

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.caminho, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            yield db

    def salvar(self, dados, projeto=None, base=0):
        if not dados["titulo"].strip() or not dados["pergunta"].strip():
            raise ValueError("Preencha o título e a pergunta na aba Pesquisa.")
        projeto = projeto or uuid4().hex
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            atual = db.execute("SELECT coalesce(max(versao),0) FROM protocolos WHERE projeto=?",
                               (projeto,)).fetchone()[0]
            if atual != base:
                raise ValueError("Há uma versão mais recente. Abra o projeto novamente.")
            chave = (projeto, atual + 1)
            db.execute("INSERT INTO protocolos(projeto,versao,dados) VALUES(?,?,?)",
                       (*chave, serializar(dados)))
            vistos = set()
            for item in dados["consultas"]:
                for row in item["resultado"]["records"]:
                    identidade = (row["source"], row["identifier"], row.get("sha256"))
                    if identidade in vistos:
                        continue
                    vistos.add(identidade)
                    ref = f"F{len(vistos)}"
                    db.execute("INSERT INTO fontes VALUES(?,?,?,?)", (*chave, ref, serializar(row)))
                    for inicio, trecho in trechos(row):
                        db.execute("INSERT INTO busca VALUES(?,?,?,?,?,?)",
                                   (*chave, ref, inicio, row.get("title") or "", trecho))
        return chave

    def projetos(self):
        with self.db() as db:
            return {r["projeto"]: (r["titulo"], r["versao"]) for r in db.execute("""
                SELECT projeto, json_extract(dados,'$.titulo') titulo, versao
                FROM protocolos p WHERE versao=(SELECT max(versao) FROM protocolos
                WHERE projeto=p.projeto) ORDER BY rowid DESC""")}

    def abrir(self, chave):
        with self.db() as db:
            r = db.execute("SELECT dados FROM protocolos WHERE projeto=? AND versao=?", chave).fetchone()
            if not r:
                raise ValueError("Versão inexistente")
            return json.loads(r[0])

    def fontes(self, chave):
        with self.db() as db:
            return {r["ref"]: json.loads(r["dados"]) for r in db.execute(
                "SELECT * FROM fontes WHERE projeto=? AND versao=? ORDER BY rowid", chave)}

    def registrar(self, chave, tipo, dados, ref=None):
        if tipo in TIPOS and not dados["texto"].strip():
            raise ValueError("Escreva o registro antes de salvar.")
        if tipo in ("Evidência", "Validação DOI") and not ref:
            raise ValueError("Vincule uma fonte.")
        if tipo == "Evidência":
            fonte = self.fontes(chave)[ref]
            citacao = dados["citacao"].strip()
            campo = fonte.get("content") or fonte.get("abstract") or {}
            if not citacao or citacao not in campo.get("text", ""):
                raise ValueError("A citação deve reproduzir um trecho da fonte selecionada.")
        with self.db() as db:
            db.execute("INSERT INTO registros(projeto,versao,ref,tipo,dados) VALUES(?,?,?,?,?)",
                       (*chave, ref, tipo, serializar(dados)))

    def recuperar(self, chave, pergunta):
        termos = list(dict.fromkeys(re.findall(r"[^\W_]+", pergunta.casefold())))[:32]
        if not termos:
            return []
        expressao = "texto : (" + " OR ".join(f'"{t}"' for t in termos) + ")"
        with self.db() as db:
            rows = db.execute("""SELECT ref,inicio,texto FROM busca WHERE busca MATCH ?
                AND projeto=? AND versao=? ORDER BY bm25(busca),rowid LIMIT 5""",
                              (expressao, *chave)).fetchall()
        fontes = self.fontes(chave)
        resultado = []
        for row in rows:
            fonte = fontes[row["ref"]]
            local = f"{fonte['source']} · {fonte['identifier']} · posição {row['inicio']}"
            resultado.append(Fonte(id=f"v{chave[1]}-{row['ref']}-{row['inicio']}",
                                   local=local, trecho=row["texto"]))
        return resultado

    def tarefa(self, chave, pergunta):
        fontes = self.recuperar(chave, pergunta)
        if not fontes:
            raise ValueError("Nenhum trecho correspondente no projeto.")
        return Tarefa(projeto=chave[0], id=uuid4().hex, objetivo=pergunta,
                      escopo=f"Trechos recuperados do protocolo v{chave[1]}", fontes=tuple(fontes))

    def revisar(self, chave, alvo, situacao, justificativa):
        if situacao not in ("Aprovado", "Revisão necessária", "Bloqueado") or not justificativa.strip():
            raise ValueError("Informe uma decisão e sua justificativa.")
        with self.db() as db:
            registro = db.execute("""SELECT id FROM registros WHERE projeto=? AND versao=?
                AND id=? AND tipo='Síntese extrativa'""", (*chave, alvo)).fetchone()
            if not registro:
                raise ValueError("Rascunho fora da versão selecionada.")
            dados = dict(rascunho=alvo, situacao=situacao, justificativa=justificativa)
            db.execute("INSERT INTO registros(projeto,versao,tipo,dados) VALUES(?,?,?,?)",
                       (*chave, "Parecer humano", serializar(dados)))

    def exportar(self, projeto):
        with self.db() as db:
            db.execute("BEGIN")
            dados = {"projeto": projeto}
            for tabela in ("protocolos", "fontes", "registros"):
                dados[tabela] = [dict(dict(r), dados=json.loads(r["dados"])) for r in db.execute(
                    f"SELECT * FROM {tabela} WHERE projeto=? ORDER BY rowid", (projeto,))]
            return dados


def sintetizar(tarefa):
    """Gera um rascunho extrativo local com atribuição de cada citação."""
    linhas = []
    vistos = set()
    for fonte in tarefa.fontes:
        if fonte.trecho not in vistos:
            linhas.append(dict(fonte=fonte.id, local=fonte.local, citacao=fonte.trecho))
            vistos.add(fonte.trecho)
    if not linhas:
        raise ValueError("A busca encontrou metadados, mas nenhum trecho pertinente.")
    return dict(pergunta=tarefa.objetivo, tarefa=tarefa.id, trechos=linhas,
                estado="Rascunho extrativo pendente de revisão")
