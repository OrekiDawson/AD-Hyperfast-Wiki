import unittest,json
from pathlib import Path
from convert import Renderer
class Test(unittest.TestCase):
    def setUp(self):
        self.p={"path":"content/player/gameplay/sample.md","old_url":"https://wiki.oreki.net/player/gameplay/sample","title":"样例"}
        self.paths={"/player/time-studies":"时间研究"}
        self.assets={"/static/a.svg":{"title":"File:A.svg","status":"asset_rights_review_required"}}
    def render(self, source, mode="fallback", meta=None):
        r=Renderer(self.p,self.paths,self.assets,mode)
        return r,r.convert(source,meta or {})
    def test_table_math_and_sources(self):
        raw=r"""## 规则

| 项 | 值 |
|---|---:|
| A | 9e15 |

句内 $\max(1,P^k)$。

$$
M_{123}=\sqrt{1.39t}.
$$
"""
        a,v=self.render(raw)
        b,w=self.render(raw,"native",{"original_url":"https://ad.example/wiki/X","original_revid":31,"original_license":"CC BY-SA 4.0","original_license_url":"https://license.example/"})
        self.assertIn("wikitable",v); self.assertIn("9e15",v)
        self.assertIn("1.39",v); self.assertNotIn("<math",v)
        self.assertIn('<math display="block">',w)
        self.assertIn("oldid=31",w); self.assertIn("license.example",w)
        self.assertEqual(a.formulas,b.formulas);self.assertEqual(len(a.formulas),2)
    def test_footnote_and_code(self):
        mark=chr(96)*3
        raw="甲[^one]与 $10^7$。\n\n[^one]: 乙 https://example.test/a\n\n"+mark+"js\nconst x = '<this $literal$>';\n[^literal]: fenced\n"+mark+"\n"
        r,out=self.render(raw)
        self.assertIn("[[#oreki-note-one|［1］]]",out)
        self.assertIn('id="oreki-note-one"',out)
        self.assertIn("乙 https://example.test/a",out)
        self.assertIn("const x = '<this $literal$>'",out)
        self.assertIn("[^literal]: fenced",out)
        self.assertEqual(len(r.footnotes),1);self.assertEqual(r.formulas,["10^7"])
    def test_links_assets_and_controls(self):
        r,x=self.render("[链接](/player/time-studies)；[不明](/unknown)\n\n![图](/static/a.svg)\n\n<a href='/player/time-studies'>原 HTML 链接</a>")
        self.assertIn("[[时间研究|链接]]",x)
        self.assertIn("[[时间研究|原 HTML 链接]]",x)
        self.assertIn("https://wiki.oreki.net/unknown",x)
        self.assertNotIn("[[File:",x)
        self.assertIn("图（原站图）",x)
        self.assertEqual({"unmapped_link","file_rights_review"},{i["type"] for i in r.flags})
    def test_committed_manifest(self):
        d=Path("batch-output")
        a=json.loads((d/"conversion.json").read_text())
        self.assertEqual(a["source_sha"],"12b707fc1262a4404ffbefaf383989916a915f8a")
        self.assertEqual(a["page_count"],140)
        self.assertEqual(len(list((d/"pages").glob("*.wiki"))),140)
        self.assertEqual(len(set(p["title"] for p in a["pages"])),140)
        self.assertGreaterEqual(sum(p["math_count"] for p in a["pages"]),1000)
        self.assertEqual(sum(p["footnote_count"] for p in a["pages"]),30)
        self.assertFalse(any(p["path"].startswith("content/ai-drafts/") for p in a["pages"]))
        for p in a["pages"]:
            v=(d/p["output"]).read_text()
            self.assertIn("[https://creativecommons.org/licenses/by-sa/4.0/ CC BY-SA 4.0]",v)
            self.assertIn('class="oreki-wiki"',v)
            self.assertNotIn('[[File:',v)
if __name__=="__main__":unittest.main(verbosity=2)
