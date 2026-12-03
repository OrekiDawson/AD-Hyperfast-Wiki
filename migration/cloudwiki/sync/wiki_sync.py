#!/usr/bin/env python3
"""Read-only CloudWiki backups and migration planning. No authenticated/write code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ENDPOINT = "https://admod.cloudwiki.us/api.php"
VERSION = 1

def now():
    return datetime.now(timezone.utc).isoformat()

def read_json(path):
    with Path(path).open(encoding="utf-8") as file:
        return json.load(file)

def write_json(path, obj):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(obj, file, ensure_ascii=False, indent=2, sort_keys=True)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def digest(obj):
    return sha(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")))

def canonical(title):
    return " ".join(title.replace("_", " ").split())

def load_mapping(path):
    data = read_json(path)
    records = data["pages"]
    if not isinstance(data["source_sha"], str) or not data["source_sha"]:
        raise ValueError("mapping lacks a pinned source SHA")
    titles = []
    for page in records:
        title = canonical(page["title"])
        if not title or any(c in title for c in "|\r\n#<>{}[]"):
            raise ValueError(f"invalid title: {title!r}")
        titles.append(title)
    if len(set(titles)) != len(titles):
        raise ValueError("duplicate destination title")
    return data, titles

def api(**query):
    params = {"action": "query", "format": "json", "formatversion": "2",
              "maxlag": "5", **query}
    req = Request(ENDPOINT + "?" + urlencode(params), method="GET",
                  headers={"User-Agent": "AD-Wiki-Migration-ReadOnly/1.0"})
    for attempt in range(3):
        try:
            with urlopen(req, timeout=15) as r:
                obj = json.load(r)
            if "error" in obj:
                error = obj["error"]
                if error.get("code") == "maxlag" and attempt < 2:
                    time.sleep(3 + attempt)
                    continue
                raise RuntimeError(f"MediaWiki {error.get('code', 'error')}: {error.get('info', '')}")
            return obj
        except HTTPError as exc:
            if exc.code in (429, 503) and attempt < 2:
                hint = exc.headers.get("Retry-After", "")
                time.sleep(max(2, min(30, int(hint))) if hint.isdigit() else 5)
                continue
            raise

def mediawiki_pages(titles):
    if not titles:
        return {}
    response = api(prop="info|revisions", inprop="protection|url",
                   rvprop="ids|timestamp|sha1|content|contentmodel", rvslots="main",
                   titles="|".join(titles)).get("query", {})
    normalized = {canonical(x["from"]): canonical(x["to"])
                  for x in response.get("normalized", [])}
    returned = {canonical(p["title"]): p for p in response.get("pages", [])}
    targets = [normalized.get(t, t) for t in titles]
    if len(set(targets)) != len(targets):
        raise ValueError("multiple mapped titles normalize to one MediaWiki page")
    result = {}
    for title, target in zip(titles, targets):
        item = returned.get(target)
        if not item:
            raise ValueError(f"API omitted result for {title!r}")
        if item.get("invalid") or item.get("interwiki"):
            raise ValueError(f"destination is not a local MediaWiki page: {title!r}")
        if item.get("missing"):
            result[title] = {"title": target, "exists": False}
            continue
        revisions = item.get("revisions", [])
        rev = revisions[0] if revisions else {}
        slot = rev.get("slots", {}).get("main", {})
        content = slot.get("content")
        result[title] = {
            "title": target, "exists": True, "pageid": item.get("pageid"),
            "namespace": item.get("ns"), "url": item.get("fullurl"),
            "redirect": item.get("redirect", False),
            "protection": item.get("protection", []), "rev": rev.get("revid"),
            "parent_rev": rev.get("parentid"), "timestamp": rev.get("timestamp"),
            "mw_sha1": rev.get("sha1"), "model": slot.get("contentmodel"),
            "sha256": sha(content) if isinstance(content, str) else None,
            "content": content,
        }
    return result


def paginated(list_name, **params):
    cursor = {}
    seen = set()
    while True:
        page = api(list=list_name, **params, **cursor)
        yield from page.get("query", {}).get(list_name, [])
        cursor = page.get("continue")
        if not cursor:
            break
        signature = digest(cursor)
        if signature in seen:
            raise RuntimeError("MediaWiki repeated a continuation cursor")
        seen.add(signature)
        time.sleep(0.4)

def inventory(out, source="cloudwiki-export"):
    """Record public article/template/category/file namespace titles & public media metadata."""
    out = Path(out)
    entries = []
    for ns in (0, 4, 6, 8, 10, 14, 828):
        for page in paginated("allpages", apnamespace=str(ns), aplimit="100"):
            entries.append({"title": canonical(page["title"]), "namespace": page["ns"],
                            "pageid": page["pageid"], "path": None,
                            "old_url": None, "origin": "CloudWiki"})
    files = list(paginated("allimages", ailimit="100", aiprop="timestamp|url|size|sha1|mime"))
    state = {"source_sha": source, "endpoint": ENDPOINT, "recorded": now(),
             "pages": sorted(entries, key=lambda x: x["title"]), "assets": files}
    write_json(out, state)
    return state


def mapped_snapshot(mapping_path, out, resume=False, batch=10, reader=mediawiki_pages,
                    interval=0.4):
    mapping, titles = load_mapping(mapping_path)
    if not 1 <= batch <= 10:
        raise ValueError("batch must be between 1 and 10")
    out = Path(out)
    identity = {"version": VERSION, "endpoint": ENDPOINT, "source_sha": mapping["source_sha"],
                "mapping_sha256": digest(mapping), "target_titles": titles}
    if out.exists():
        if not resume:
            raise ValueError("output exists: use --resume or a fresh output")
        state = read_json(out)
        if any(state.get(k) != v for k, v in identity.items()):
            raise ValueError("checkpoint does not match pinned mapping")
        if state["cursor"] != len(state["pages"]) or set(state["pages"]) != set(titles[:state["cursor"]]):
            raise ValueError("checkpoint cursor/pages mismatch")
    else:
        state = {**identity, "started": now(), "cursor": 0, "pages": {}, "complete": False}
        write_json(out, state)
    while state["cursor"] < len(titles):
        start = state["cursor"]
        group = titles[start:start + batch]
        records = reader(group)
        if set(records) != set(group):
            raise ValueError("batch result omits or adds titles")
        state["pages"].update(records)
        state["cursor"] += len(group)
        state["updated"] = now()
        write_json(out, state)
        if interval and state["cursor"] < len(titles):
            time.sleep(interval)
    concrete = [v["title"] for v in state["pages"].values()]
    if len(set(concrete)) != len(concrete):
        raise ValueError("cross-batch title normalization collision")
    state["complete"] = True
    state["finished"] = now()
    state["existing"] = sum(p["exists"] for p in state["pages"].values())
    write_json(out, state)
    return state

def plan(mapping_path, wanted_path, live_path, out, baseline_path=None):
    mapping, titles = load_mapping(mapping_path)
    wanted_data = read_json(wanted_path)
    if wanted_data.get("source_sha") != mapping["source_sha"]:
        raise ValueError("desired payload source SHA differs from mapping")
    desired = wanted_data["pages"]
    if not isinstance(desired, dict) or set(desired) - set(titles):
        raise ValueError("desired pages must be keyed by mapped destination title")
    live = read_json(live_path)
    if (not live.get("complete") or live.get("endpoint") != ENDPOINT or
            live.get("mapping_sha256") != digest(mapping) or set(live["pages"]) != set(titles)):
        raise ValueError("complete, matching destination snapshot required")
    baseline = read_json(baseline_path) if baseline_path else {"pages": {}}
    if baseline_path and (not baseline.get("complete") or baseline.get("endpoint") != ENDPOINT or
                          baseline.get("mapping_sha256") != digest(mapping)):
        raise ValueError("complete, matching baseline required")
    entries = []
    for title in titles:
        current = live["pages"][title]
        payload = desired.get(title)
        item = {"title": title, "actual_title": current["title"], "remote_rev": current.get("rev")}
        if not isinstance(payload, str) or not payload.strip():
            item["status"] = "NO_APPROVED_PAYLOAD"
        elif not current["exists"]:
            item.update(status="CREATE_ONLY_REVIEW_REQUIRED",
                        desired_sha256=sha(payload),
                        preconditions={"createonly": True, "must_requery_before_apply": True,
                                       "must_confirm_rights": ["createpage", "edit"]})
        elif current.get("sha256") is None or current.get("rev") is None:
            item["status"] = "UNREADABLE_PROTECT"
        elif current["sha256"] == sha(payload):
            item.update(status="MATCH_NO_WRITE", desired_sha256=sha(payload))
        else:
            old = baseline["pages"].get(title, {})
            if (old.get("sha256") and current.get("pageid") == old.get("pageid") and
                    current["rev"] == old.get("rev") and current["sha256"] == old.get("sha256")):
                item["status"] = "EXISTING_UNCHANGED_KEEP"
            elif old.get("exists"):
                item["status"] = "CONTRIBUTOR_CHANGE_PROTECT"
            else:
                item["status"] = "EXISTING_PAGE_PROTECT"
            item.update(desired_sha256=sha(payload), live_sha256=current["sha256"],
                        protected=current.get("protection", []))
        entries.append(item)
    report = {"version": VERSION, "read_only": True, "source_sha": mapping["source_sha"],
              "mapping_sha256": digest(mapping), "snapshot_finished": live.get("finished"),
              "created": now(), "entries": entries}
    write_json(out, report)
    return report

def verify(plan_path, fresh_path, out):
    original, fresh = read_json(plan_path), read_json(fresh_path)
    if (not fresh.get("complete") or fresh.get("endpoint") != ENDPOINT or
            original.get("mapping_sha256") != fresh.get("mapping_sha256")):
        raise ValueError("fresh complete matching snapshot required")
    rows = []
    for row in original["entries"]:
        if row["status"] not in ("CREATE_ONLY_REVIEW_REQUIRED", "MATCH_NO_WRITE"):
            continue
        latest = fresh["pages"][row["title"]]
        if not latest["exists"]:
            status = "NOT_PRESENT"
        elif latest.get("sha256") == row["desired_sha256"]:
            status = "EXACT_CONTENT_MATCH"
        else:
            status = "DIFFERENT_PROTECT"
        rows.append({"title": row["title"], "status": status, "rev": latest.get("rev")})
    write_json(out, {"source_sha": original["source_sha"], "verified": now(), "entries": rows})
    return rows



def prepare_wanted(conversion_path, approvals_path, out):
    """Load only individually approved conversion artifacts, bound to exact hashes."""
    conversion_path = Path(conversion_path)
    data, approval = read_json(conversion_path), read_json(approvals_path)
    if data.get("source_sha") != approval.get("source_sha"):
        raise ValueError("approvals do not match the source SHA")
    root = conversion_path.parent.resolve()
    pages = {x["title"]: x for x in data["pages"]}
    if len(pages) != len(data["pages"]):
        raise ValueError("duplicate conversion titles")
    requested = approval["approved_sha256_by_title"]
    if not isinstance(requested, dict):
        raise ValueError("approved hash mapping required")
    wanted = {}
    for title, expected in requested.items():
        page = pages.get(title)
        if not page or page.get("status") != "converted" or page.get("flags"):
            raise ValueError(f"unreviewed or missing conversion for {title!r}")
        source = (root / page["output"]).resolve()
        if not source.is_relative_to(root) or not source.is_file():
            raise ValueError(f"unsafe conversion output path for {title!r}")
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected or page.get("sha256") != expected:
            raise ValueError(f"approval or conversion SHA mismatch for {title!r}")
        wanted[title] = raw.decode("utf-8")
    write_json(out, {"source_sha": data["source_sha"], "pages": wanted})
    return wanted


def extract_backup(snapshot_path, output_dir):
    """Offline only: reconstruct verified public sources into a newly created directory."""
    snap = read_json(snapshot_path)
    if not snap.get("complete") or snap.get("endpoint") != ENDPOINT:
        raise ValueError("complete CloudWiki snapshot required")
    extracted = []
    for title, data in sorted(snap["pages"].items()):
        if not data.get("exists"):
            continue
        text = data.get("content")
        if not isinstance(text, str) or not data.get("rev") or sha(text) != data.get("sha256"):
            raise ValueError(f"backup data missing or checksum mismatch: {title!r}")
        extracted.append((title, data))
    out = Path(output_dir)
    out.mkdir(mode=0o700)
    manifest = []
    for i, (title, data) in enumerate(extracted, 1):
        filename = f"{i:04d}.wikitext" if data.get("model") == "wikitext" else f"{i:04d}.source"
        file = out / filename
        file.write_bytes(data["content"].encode("utf-8"))
        if hashlib.sha256(file.read_bytes()).hexdigest() != data["sha256"]:
            raise OSError(f"write/read verification failed for {filename}")
        manifest.append({"file":filename, "title":title, "rev":data["rev"],
                         "model":data.get("model"), "sha256":data["sha256"]})
    write_json(out / "manifest.json", {"source_sha": snap["source_sha"],
                                      "endpoint": ENDPOINT, "pages": manifest})
    return manifest


def main():
    import collections
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("inventory")
    p.add_argument("--output", required=True)
    p = sub.add_parser("snapshot")
    p.add_argument("--mapping", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--batch", type=int, default=10)
    p = sub.add_parser("plan")
    for field in ("mapping", "wanted", "live", "output"):
        p.add_argument("--" + field, required=True)
    p.add_argument("--baseline")
    p = sub.add_parser("prepare-wanted")
    p.add_argument("--conversion", required=True)
    p.add_argument("--approvals", required=True)
    p.add_argument("--output", required=True)
    p = sub.add_parser("extract-backup")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--output-dir", required=True)
    p = sub.add_parser("verify")
    for field in ("plan", "fresh", "output"):
        p.add_argument("--" + field, required=True)
    a = parser.parse_args()
    if a.command == "inventory":
        info = inventory(a.output)
        print(json.dumps({"titles": len(info["pages"]), "files": len(info["assets"])}))
    elif a.command == "snapshot":
        s = mapped_snapshot(a.mapping, a.output, a.resume, a.batch)
        print(json.dumps({"snapshot": str(a.output), "mapped": s["cursor"],
                          "existing": s["existing"]}))
    elif a.command == "prepare-wanted":
        rows = prepare_wanted(a.conversion, a.approvals, a.output)
        print(json.dumps({"hash_bound_approved_payloads":len(rows)}))
    elif a.command == "extract-backup":
        rows = extract_backup(a.snapshot, a.output_dir)
        print(json.dumps({"sources_reconstructed_and_read_back":len(rows)}))
    elif a.command == "plan":
        result = plan(a.mapping, a.wanted, a.live, a.output, a.baseline)
        print(json.dumps(collections.Counter(x["status"] for x in result["entries"])))
    else:
        rows = verify(a.plan, a.fresh, a.output)
        print(json.dumps(collections.Counter(x["status"] for x in rows)))

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
