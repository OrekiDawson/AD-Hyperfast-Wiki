#!/usr/bin/env python3
"""Build a dry-run-only exact route manifest, never a deployment target."""
import json
from pathlib import Path
from urllib.parse import quote, urlsplit
HERE=Path(__file__).resolve().parent
old=json.loads((HERE/'legacy-map.json').read_text())
source=json.loads((HERE/'pages.json').read_text())
new="https://admod.cloudwiki.us"
paths={}
for entry in old:
    u=urlsplit(entry["old_url"])
    path=u.path
    assert u.scheme=="https" and u.netloc=="wiki.oreki.net" and not u.query and not u.fragment
    assert path.startswith("/") and not path.startswith("//")
    assert path not in paths,path
    paths[path]={"title":entry["target_title"],
                 "target_url":new+"/wiki/"+quote(entry["target_title"].replace(" ","_"),safe="/:"),
                 "kind":entry["kind"],"source_path":entry["source_path"]}
pending={}
for item in source["legacy_machine_routes"]:
    u=urlsplit(item["old_url"])
    assert u.path not in paths and u.path not in pending, u.path
    pending[u.path]={"kind":item["kind"],"suggested_target_category":item["suggested_target_category"],
                     "status":"requires-live-category-verification"}
result={
    "state":"staging-not-deployed",
    "source_sha":source["source_sha"], "source_origin":"https://wiki.oreki.net", "destination_origin":new,
    "rules":{"matching":"exact path only; no wildcard or catch-all","query":"carry only utm_* campaign metadata; drop all unknown query parameters and MediaWiki action, title, oldid and diff controls; never concatenate arbitrary parameters",
             "fragment":"client-side only; preserve supplied fragment exactly as a fallback; Quartz vs MediaWiki anchors require individual live verification",
             "activation":"No redirect until destination title/main namespace and old-to-new connectivity are verified. Unknown paths and unresolved categories stay on old site."},
    "paths":paths,"generated_pending":pending}
(HERE/'redirect-staging.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print(f"stage only: {len(paths)} exact mappings, {len(pending)} category routes not activated")
