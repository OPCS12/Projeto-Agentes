import unittest
import json
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch
from otavio.science import ScienceGateway, ScienceError, NotFound, normalize_doi

class FixtureHTTP:
    def __init__(self):
        self.calls=[]
    def get(self, source,path,params):
        self.calls.append((source,path,params))
        if source=="pubmed" and path=="esearch.fcgi":
            data={"esearchresult":{"idlist":["123"],"count":"1"}}
        elif source=="pubmed":
            return b'<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>123</PMID><Article><ArticleTitle>PBMC study</ArticleTitle><Abstract><AbstractText>Results</AbstractText></Abstract></Article></MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">10.1234/test</ArticleId></ArticleIdList></PubmedData></PubmedArticle></PubmedArticleSet>'
        elif source=="europe_pmc":
            data={"hitCount":1,"resultList":{"result":[{"source":"MED","id":"123","title":"PBMC study","pmid":"123","abstractText":"Results"}]}}
        elif source=="crossref":
            data={"message":{"DOI":"10.1234/test","title":["PBMC study"]}}
        elif source=="openalex":
            data={"meta":{"count":1},"results":[{"id":"https://openalex.org/W1","display_name":"PBMC study","is_retracted":False}]}
        else:
            raise AssertionError(source)
        return json.dumps(data).encode()

class ScienceTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db=Path(self.temp.name)/"audit.sqlite"
        self.http=FixtureHTTP()
        self.g=ScienceGateway(self.db,transport=self.http)
        self.p=self.g.bind("test-run","pesquisador")
        self.r=self.g.bind("test-run","revisor")

    def test_four_remote_integrations(self):
        for op,kwargs in [
            ("pubmed_search",{"query":"PBMC"}),("europe_pmc_search",{"query":"PBMC"}),
            ("crossref_doi",{"doi":"https://doi.org/10.1234/TEST"}),("openalex_search",{"query":"PBMC"})]:
            for agent in (self.p,self.r):
                result=agent.invoke(op,**kwargs)
                self.assertEqual(result["status"],"ok")
                self.assertTrue(result["records"][0]["identifier"])
            self.assertNotEqual(self.p._agent,self.r._agent)
        self.assertEqual(len(self.http.calls),10)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT count(DISTINCT agent) FROM science_audit").fetchone()[0],2)
            self.assertEqual(db.execute("SELECT count(*) FROM science_audit WHERE status='ok'").fetchone()[0],8)

    def test_permissions_no_call(self):
        editor=self.g.bind("test-run","editor")
        self.assertEqual(editor.available,())
        with self.assertRaises(ScienceError): editor.invoke("pubmed_search",query="PBMC")
        self.assertEqual(self.http.calls,[])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT status FROM science_audit").fetchone()[0],"denied")

    def test_policy_revocation(self):
        g=ScienceGateway(self.db,permissions={"revisor":{"crossref_doi"}},transport=self.http)
        self.assertEqual(g.bind("test-run","revisor").available,("crossref_doi",))
        with self.assertRaises(ScienceError): g.bind("test-run","revisor").invoke("openalex_search",query="PBMC")

    def test_cota_persiste_independente(self):
        g=ScienceGateway(self.db,max_calls_per_agent=1,max_calls_per_run=2,transport=self.http)
        g.bind("test-run","pesquisador").invoke("openalex_search",query="PBMC")
        g2=ScienceGateway(self.db,max_calls_per_agent=1,max_calls_per_run=2,transport=self.http)
        with self.assertRaises(ScienceError): g2.bind("test-run","pesquisador").invoke("openalex_search",query="PBMC")
        self.assertEqual(g2.bind("test-run","revisor").invoke("openalex_search",query="PBMC")["status"],"ok")

    def test_error_not_empty_success(self):
        with patch.object(self.http,"get",side_effect=ScienceError("HTTP 429")):
            self.assertEqual(self.r.invoke("openalex_search",query="PBMC")["status"],"error")
        with patch.object(self.http,"get",side_effect=NotFound()):
            self.assertEqual(self.r.invoke("crossref_doi",doi="10.1234/test")["status"],"not_found")

    def test_invalid_doi_and_query(self):
        for arg in ["https://evil.example", "10.1234/has space"]:
            with self.assertRaises(ScienceError): normalize_doi(arg)
        self.assertEqual(self.r.invoke("pubmed_search",query="",limit=100)["status"],"error")
        self.assertEqual(self.http.calls,[])

    def test_doi_mismatch(self):
        with patch.object(self.http,"get",return_value=b'{"message":{"DOI":"10.1234/other"}}'):
            self.assertEqual(self.r.invoke("crossref_doi",doi="10.1234/test")["status"],"error")

    def test_pdf_page_and_scope(self):
        from pypdf import PdfWriter
        p=Path(self.temp.name)/"article.pdf"
        from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
        w=PdfWriter()
        page=w.add_blank_page(200,200)
        font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),
                               NameObject("/Subtype"):NameObject("/Type1"),
                               NameObject("/BaseFont"):NameObject("/Helvetica")})
        page[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F1"):w._add_object(font)})})
        stream=DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 20 100 Td (PBMC pilot) Tj ET")
        page[NameObject("/Contents")]=w._add_object(stream)
        w.add_blank_page(100,100)
        w.write(p)
        self.g.register_pdf("test-run","article",p)
        for agent in [self.p,self.r]:
            result=agent.invoke("pdf_read",document_id="article")
            self.assertEqual(result["status"],"ok")
            row=result["records"][0]
            self.assertEqual(row["page"],1)
            self.assertIn("PBMC pilot",row["content"]["text"])
            self.assertFalse(row["needs_ocr_or_visual_review"])
            blank=agent.invoke("pdf_read",document_id="article",first_page=2,last_page=2)
            self.assertTrue(blank["records"][0]["needs_ocr_or_visual_review"])
            self.assertEqual(len(row["sha256"]),64)
        self.assertEqual(self.g.bind("different-run","revisor").invoke("pdf_read",document_id="article")["status"],"error")
        self.assertEqual(self.p.invoke("pdf_read",document_id="../article.pdf")["status"],"error")
        self.assertEqual(self.p.invoke("pdf_read",document_id="article",last_page=9)["status"],"error")

    def test_sdk_factory_filters_using_mock(self):
        import sys, types
        from otavio.sdk_science import make_tools
        sdk=types.ModuleType("agents")
        sdk.function_tool=lambda f,**kw:f
        with patch.dict(sys.modules,{"agents":sdk}):
            self.assertEqual(len(make_tools(self.r)),5)
            self.assertEqual(make_tools(self.g.bind("test-run","editor")),[])

if __name__=="__main__":
    unittest.main()
