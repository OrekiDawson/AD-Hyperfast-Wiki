#!/usr/bin/env python3
"""Validate pin, coverage, collisions, attribution and deterministic output."""
import argparse, csv, hashlib, json, subprocess, tempfile, unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument('--root',type=Path,default=HERE)
ap.add_argument('--repo',type=Path,default=Path.home()/'AD-Oreki-Edition/Wiki')
ns=ap.parse_args()
root=ns.root
data = json.loads((root/'pages.json').read_text())
routes = json.loads((root/'legacy-map.json').read_text())
pages = data['pages']; assets = data['assets']
public = data['public_index_check']
titles = set(x['title'] for x in pages)
def normalized(url):
    u=urlsplit(url)
    assert u.netloc=='wiki.oreki.net' and u.scheme=='https',url
    return unicodedata.normalize('NFC',unquote(u.path))
def git(*args):
    return subprocess.check_output(["git", "-C", str(ns.repo), *args])
assert public['enabled'] and not public['missing_source_pages']
assert len(pages) == len(titles)
assert len(routes) == len({normalized(x['old_url']) for x in routes})
assert all(x['target_title'] in titles for x in routes)
assert len(assets) == len({x['title'] for x in assets})
assert all(x['old_url'].startswith('https://wiki.oreki.net/') for x in assets)
assert public['index_entry_count'] == len(pages) + len(data['legacy_machine_routes'])
assert all(x['kind']=='generated_tag_route' for x in data['legacy_machine_routes'])
assert all(not x['path'].split('/')[1] in {'ai-drafts','private','templates','.obsidian'} for x in pages)
assert all(set(x).issuperset({'original_url','original_revid','original_license_url'}) for x in pages if x['kind']=='original_translation')
assert all(x['sha256']==hashlib.sha256(git("show",data['source_sha']+':'+x['path'])).hexdigest() for x in assets)
assert all(x['source_blob_sha256']==hashlib.sha256(git("show",data['source_sha']+':'+x['path'])).hexdigest() for x in pages)
assert any(x['kind']=='homepage' and x['title']=='首页' for x in pages)
assert all(x['old_url'] in {r['old_url'] for r in routes} for x in pages)
with (root/'old-to-new.csv').open() as f:
    assert list(csv.DictReader(f)) == routes
with tempfile.TemporaryDirectory() as t:
    subprocess.run([str(HERE/'generate-map.py'),'--repo',str(ns.repo),'--ref',data['source_sha'],'--out',t,'--published-index',str(root/'public-index.json')],check=True)
    for f in ('pages.json','legacy-map.json','old-to-new.csv'):
        assert (Path(t)/f).read_bytes() == (root/f).read_bytes(), f
print("PASS: snapshot SHA, title and route uniqueness, index coverage, no draft leak, upstream attribution, asset/source hashes, CSV export, deterministic rerun")
