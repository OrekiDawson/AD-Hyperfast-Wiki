import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import wiki_sync as ws

class DryRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.mapping = self.p("mapping.json")
        self.titles = ["首页", "模板:导航", "另一个页面"]
        self.sha = "fixture-aabb"
        self.save_mapping()
    def p(self, name):
        return self.root / name
    def save_mapping(self):
        ws.write_json(self.mapping, {"source_sha": self.sha, "pages": [
            {"title": k, "path": str(i), "old_url": "https://wiki.oreki.net/" + str(i)}
            for i, k in enumerate(self.titles)]})
    def reader(self, titles, existing=None):
        existing = existing or {}
        return {t: {"title":t, "exists":False, **existing.get(t, {})} for t in titles}
    def snapshot(self, name, existing=None):
        path = self.p(name)
        ws.mapped_snapshot(self.mapping, path, batch=2,
                           reader=lambda t: self.reader(t, existing), interval=0)
        return path
    def wanted(self, data=None):
        p = self.p("desired.json")
        ws.write_json(p, {"source_sha":self.sha,
                         "pages": data or {t:"期望" for t in self.titles}})
        return p
    def test_resume_cursor_after_interruption(self):
        p = self.p("snap.json")
        def interrupted(t):
            if "另一个页面" in t: raise RuntimeError("fixture network fault")
            return self.reader(t)
        with self.assertRaises(RuntimeError):
            ws.mapped_snapshot(self.mapping,p,batch=2,reader=interrupted,interval=0)
        self.assertEqual(ws.read_json(p)["cursor"],2)
        self.assertFalse(ws.read_json(p)["complete"])
        requested = []
        def finish(t):
            requested.extend(t)
            return self.reader(t)
        result = ws.mapped_snapshot(self.mapping,p,resume=True,batch=2,reader=finish,interval=0)
        self.assertTrue(result["complete"])
        self.assertEqual(requested,["另一个页面"])
    def test_changed_mapping_never_resumes(self):
        p = self.snapshot("snap.json")
        self.titles[1] = "模板:替代"
        self.save_mapping()
        with self.assertRaises(ValueError):
            ws.mapped_snapshot(self.mapping,p,resume=True,reader=self.reader,interval=0)
    def test_existing_pages_not_updated_and_contributor_conflict_protected(self):
        old = self.snapshot("old.json", {"首页":{
            "exists":True,"rev":1,"pageid":1,"sha256":ws.sha("人写的")}})
        live = self.snapshot("live.json", {"首页":{
            "exists":True,"rev":2,"pageid":1,"sha256":ws.sha("他人改过")},
             "模板:导航":{"exists":True,"rev":4,"pageid":4,"sha256":ws.sha("人写的")}})
        res = ws.plan(self.mapping,self.wanted(),live,self.p("plan.json"),old)
        result = {x["title"]:x for x in res["entries"]}
        self.assertEqual(result["首页"]["status"], "CONTRIBUTOR_CHANGE_PROTECT")
        self.assertEqual(result["模板:导航"]["status"], "EXISTING_PAGE_PROTECT")
        self.assertTrue(result["另一个页面"]["preconditions"]["createonly"])
        self.assertTrue(res["read_only"])
    def test_verify_readback_hash_and_revision(self):
        live = self.snapshot("live.json")
        planfile = self.p("plan.json")
        ws.plan(self.mapping,self.wanted(),live,planfile)
        after = self.snapshot("after.json", {"首页":{"exists":True,"rev":2,
                              "sha256":ws.sha("期望")}, "模板:导航":{
                              "exists":True,"rev":3,"sha256":ws.sha("差异")}})
        res = ws.verify(planfile,after,self.p("verify.json"))
        self.assertEqual([x["status"] for x in res],
                         ["EXACT_CONTENT_MATCH","DIFFERENT_PROTECT","NOT_PRESENT"])
        self.assertEqual(res[0]["rev"],2)
    def test_namespace_preservation_and_unreadable_existing(self):
        with patch.object(ws,"api", return_value={"query":{
            "normalized":[{"from":"模板:导航页","to":"Template:导航页"}],
            "pages":[{"title":"Template:导航页","ns":10,"pageid":9,
                      "protection":[{"type":"edit","level":"sysop"}],
                      "revisions":[{"revid":4,"slots":{"main":{"contentmodel":"wikitext",
                                                             "content":"条目"}}}]},
                     {"title":"首页","pageid":4}]}}):
            got = ws.mediawiki_pages(["模板:导航页","首页"])
        self.assertEqual(got["模板:导航页"]["namespace"],10)
        self.assertEqual(got["模板:导航页"]["sha256"],ws.sha("条目"))
        self.assertTrue(got["首页"]["exists"])
        self.assertIsNone(got["首页"]["content"])
    def test_local_restore_verified_and_corruption_refused(self):
        live = self.snapshot("restore-source.json", {"首页":{"exists":True,"rev":1,
                             "sha256":ws.sha("原内容"), "content":"原内容", "model":"wikitext"}})
        reconstructed=ws.extract_backup(live,self.p("extract"))
        self.assertEqual(reconstructed[0]["sha256"],ws.sha("原内容"))
        self.assertEqual((self.p("extract") / "0001.wikitext").read_text(),"原内容")
        obj=ws.read_json(live)
        obj["pages"]["首页"]["content"]="篡改"
        ws.write_json(live,obj)
        with self.assertRaises(ValueError):
            ws.extract_backup(live,self.p("corrupt"))
        self.assertFalse(self.p("corrupt").exists())
    def test_prepare_wanted_only_exact_approved_clean_artifact(self):
        c,a,g = (self.p(x) for x in ("conversion.json","approvals.json","wanted.json"))
        self.p("converted.wiki").write_bytes("合格".encode())
        page={"title":"首页","status":"converted","flags":[],"output":"converted.wiki","sha256":ws.sha("合格")}
        ws.write_json(c,{"source_sha":self.sha,"pages":[page]})
        ws.write_json(a,{"source_sha":self.sha,"approved_sha256_by_title":{}})
        self.assertEqual(ws.prepare_wanted(c,a,g),{})
        ws.write_json(a,{"source_sha":self.sha,"approved_sha256_by_title":{"首页":ws.sha("合格")}})
        self.assertEqual(ws.prepare_wanted(c,a,g),{"首页":"合格"})
        self.p("converted.wiki").write_bytes("改过".encode())
        with self.assertRaises(ValueError):
            ws.prepare_wanted(c,a,g)
        page["flags"]=[{"type":"rights-review","value":"diagram"}]
        ws.write_json(c,{"source_sha":self.sha,"pages":[page]})
        with self.assertRaises(ValueError):
            ws.prepare_wanted(c,a,g)
    def test_normalization_collision_fails_closed(self):
        with patch.object(ws,"api",return_value={"query":{
            "normalized":[{"from":"模板:导航","to":"Template:导航"}],
            "pages":[{"title":"Template:导航","missing":True}]}}):
            with self.assertRaises(ValueError):
                ws.mediawiki_pages(["模板:导航","Template:导航"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
