#!/usr/bin/env python3
"""Produce a deterministic, read-only Git-snapshot migration inventory."""
import argparse
import csv
import hashlib
import json
import posixpath
import re
import subprocess
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
import yaml

HOST = "https://wiki.oreki.net"
ATTRIBUTION = "反物质维度MOD 知识库贡献者"
LICENSE = "https://creativecommons.org/licenses/by-sa/4.0/"
IMAGE = re.compile(r"\.(?:svg|png|gif|webp|jpe?g|avif|ico)$", re.I)
MARKDOWN_IMG = re.compile(r"!\[[^\]]*\]\(\s*<?([^\s>)]+)")
HTML_IMG = re.compile(r"<img\b[^>]*\bsrc=[\"']([^\"']+)", re.I)
OBSIDIAN_IMG = re.compile(r"!\[\[([^|\]#]+)(?:[|#][^\]]*)?\]\]")
ILLEGAL = re.compile(r"[\x00-\x1f\x7f<>\[\]{}|#%]")
EXCLUDE_PARTS = {"private", "templates", ".obsidian", "ai-drafts"}
SNAPSHOT = "12b707fc1262a4404ffbefaf383989916a915f8a"

def slug_route(p):
    p = str(p).removesuffix(".md").lstrip("/")
    if p == "index":
        return "/"
    p = p.replace(" ", "-").replace("&", "-and-").replace("%", "-percent-").replace("?", "-q-").replace("#", "")
    return "/" + quote(p, safe="/-._~")

def mw_title(title):
    title = unicodedata.normalize("NFC", re.sub(r"[\s_]+", " ", title)).strip()
    out = title[:1].upper() + title[1:]
    if not out or ILLEGAL.search(out) or len(out.encode("utf-8")) > 255 or out in (".", "..") or out.startswith(":"):
        raise ValueError(f"Invalid target title: {title!r}")
    return out

def parse_md(text):
    m = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)",text,re.S)
    if not m:
        return {},text
    return yaml.safe_load(m.group(1)) or {},text[m.end():]

def write_json(path, obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--repo",type=Path,default=Path.home()/"AD-Oreki-Edition/Wiki")
    ap.add_argument("--ref",default=SNAPSHOT)
    ap.add_argument("--out",type=Path,default=Path(__file__).parent)
    ap.add_argument("--published-index",type=Path,help="Optional read-only copy of published Quartz contentIndex.json")
    a=ap.parse_args()
    def git(*args): return subprocess.check_output(["git","-C",str(a.repo),*args])
    sha=git("rev-parse",a.ref+"^{commit}").decode().strip()
    paths=git("ls-tree","-rz","--name-only",sha).decode().rstrip("\x00").split("\x00")
    known=set(paths)
    def get(path): return git("show",f"{sha}:{path}")
    def text(path): return get(path).decode("utf-8")
    config=yaml.safe_load(text("quartz.config.yaml"))
    ignores=set(config.get("configuration",{}).get("ignorePatterns",[]))
    published=set(json.loads(a.published_index.read_text())) if a.published_index else None
    pages=[]; excluded=[]; redirects={}; target_keys={}; unresolved_assets=defaultdict(set); asset_refs=defaultdict(set)
    def legacy(route, title, kind, owner):
        if route in redirects and redirects[route]["target_title"] != title:
            raise ValueError(f"legacy collision {route}: {redirects[route]} vs {title}")
        redirects.setdefault(route,{"old_url":HOST+route,"target_title":title,"kind":kind,"source_path":owner})
    upstream={}
    mf=json.loads(text("docs/translation/original-image-manifest.json"))
    for page in mf["pages"]:
        for img in page.get("images",[]):
            if img.get("local_path"):
                upstream[img["local_path"].lstrip("/")]=img
    for p in paths:
        if not p.startswith("content/") or not p.endswith(".md"): continue
        rel=p.removeprefix("content/")
        if EXCLUDE_PARTS.intersection(Path(rel).parts) or any(x in ignores for x in Path(rel).parts):
            excluded.append({"path":p,"reason":"quartz-ignore"})
            continue
        meta, body=parse_md(text(p))
        if any(meta.get(k) is True for k in ("archive","draft","unlisted","private")) or meta.get("publish") is False:
            excluded.append({"path":p,"reason":"frontmatter-excluded","replaced_by":meta.get("replaced_by")})
            continue
        source_title=meta["title"]
        title=mw_title("首页" if rel=="index.md" else source_title)
        if title in target_keys:
            raise ValueError(f"page title collision {title!r}: {p} vs {target_keys[title]}")
        target_keys[title]=p
        slug=rel.removesuffix(".md")
        route=slug_route(rel)
        old_variants=set()
        if rel=="index.md": old_variants.add("/index")
        if rel.endswith("/index.md"):
            parent=route.removesuffix("/index")
            old_variants.update([parent,parent+"/"])
        old_variants.update(slug_route(str(t)) for t in meta.get("aliases",[]) if t)
        item={"path":p,"slug":slug,"old_url":HOST+route,"title":title,"source_title":source_title,
              "kind":"homepage" if rel=="index.md" else "original_translation" if rel.startswith("player/original/ow-") else "section" if rel.endswith("/index.md") else "article", "attribution":ATTRIBUTION,"site_text_license_url":LICENSE,"source_blob_sha256":hashlib.sha256(get(p)).hexdigest(),"tags":meta.get("tags",[]),"legacy_urls":[HOST+x for x in sorted(old_variants-{route})]}
        for key in ("original_title","original_url","original_revid","original_license","original_license_url","translation_status","review_status"):
            if key in meta: item[key]=meta[key]
        item["source_attribution_history"]="https://github.com/OrekiDawson/AD-Oreki-Wiki/commits/"+sha+"/"+quote(p,safe="/")
        if published is not None:
            item["seen_in_public_index"] = slug in published or (rel=="index.md" and ("index" in published or "" in published))
        pages.append(item)
        legacy(route,title,"canonical",p)
        for variant in old_variants-{route}: legacy(variant,title,"legacy_alias_or_directory",p)
        for pattern in (MARKDOWN_IMG,HTML_IMG,OBSIDIAN_IMG):
            for ref in pattern.findall(body):
                ref=unquote(ref)
                u=urlsplit(ref)
                if u.netloc and u.netloc!="wiki.oreki.net":
                    unresolved_assets[ref].add(p)
                    continue
                path=u.path.lstrip("/") if u.path.startswith("/") else posixpath.normpath(posixpath.join(posixpath.dirname(p),u.path))
                if path not in known and path.startswith("static/"):
                    path=f"content/{path}"
                if path in known and IMAGE.search(path): asset_refs[path].add(p)
                else: unresolved_assets[ref].add(p)
    assets=[]
    for p in paths:
        if not (p.startswith("static/") or p in asset_refs) or not IMAGE.search(p):continue
        provenance=upstream.get(p,{})
        asset={"path":p,"old_url":HOST+"/"+quote(p.removeprefix("content/"),safe="/"),"title":"File:"+mw_title(p.rsplit("/",1)[-1]),"sha256":hashlib.sha256(get(p)).hexdigest(),"referenced_by":sorted(asset_refs[p]),"status":"licensed_by_manifest" if provenance.get("license") and provenance.get("attribution") else "asset_rights_review_required","provenance":{k:provenance[k] for k in ("title","status","source_url","license","attribution") if provenance.get(k)}}
        assets.append(asset)
    if len({x["title"] for x in assets})!=len(assets):raise ValueError("target asset collision")
    machine=[]
    if published is not None:
        for p in sorted(published-{x["slug"] for x in pages}):
            route=slug_route(p)
            if route in redirects: continue
            machine.append({"old_url":HOST+route,"kind":"generated_tag_route" if p=="tags" or p.startswith("tags/") else "unmapped_index_route","suggested_target_category":None if p=="tags" or not p.startswith("tags/") else "Category:"+unquote(p.removeprefix("tags/"))})
    a.out.mkdir(parents=True,exist_ok=True)
    write_json(a.out/"pages.json",{"source_sha":sha,"old_origin":HOST,"pages":pages,"assets":assets,"blocked_image_references":[{"reference":key,"pages":sorted(value)} for key,value in sorted(unresolved_assets.items())],"excluded":excluded,"legacy_machine_routes":machine,
        "public_index_check":{"enabled":published is not None,"index_entry_count":len(published or []),"missing_source_pages":[x["path"] for x in pages if x.get("seen_in_public_index") is False]}})
    write_json(a.out/"legacy-map.json",list(x for _,x in sorted(redirects.items())))
    with (a.out/"old-to-new.csv").open("w",encoding="utf-8",newline="") as outfile:
        csv_writer=csv.DictWriter(outfile,fieldnames=["old_url","target_title","kind","source_path"])
        csv_writer.writeheader();csv_writer.writerows(x for _,x in sorted(redirects.items()))
    print(f"source={sha} pages={len(pages)} assets={len(assets)} routes={len(redirects)} excluded={len(excluded)} machine_routes={len(machine)} unresolved_image_refs={len(unresolved_assets)}")
if __name__=="__main__": main()
