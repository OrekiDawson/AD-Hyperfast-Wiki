#!/usr/bin/env python3
"""Purely offline pinned Markdown -> wikitext batch. No network or authentication."""
import argparse, hashlib, html, json, re, subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit
import yaml
from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode

BASE = "https://wiki.oreki.net"
LICENCE = "https://creativecommons.org/licenses/by-sa/4.0/"
HISTORY = "https://github.com/OrekiDawson/AD-Oreki-Wiki/commits/main/content/"
def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def esc(s):
    # Escaping literal syntax is important for its semantic round trip.
    s = html.escape(s, quote=False)
    return re.sub(r"[\[\]{}|']|__(?=[A-Z])", lambda f: ''.join(f'&#{ord(c)};' for c in f[0]), s)

def local_key(u):
    p = urlsplit(u)
    if p.hostname not in (None,"wiki.oreki.net"): return None
    path = unquote(p.path).rstrip("/") or "/"
    path = re.sub(r"/index(?:\.html|\.md)?$", "",path) or "/"
    return re.sub(r"\.(?:md|html)$", "", path) or "/"

def token_rule(delim, typ):
    def rule(state, silent):
        p=state.pos; t=state.src
        if not t.startswith(delim,p): return False
        if typ=="math" and (p+1==len(t) or t[p+1].isspace() or t.startswith("$$",p)): return False
        end=t.find("]]" if typ=="wikilink" else "$",p+len(delim))
        if typ=="math":
            while end>p and t[end-1]=="\\": end=t.find("$",end+1)
        if end<=p+len(delim) or "\n" in t[p:end] or (typ=="math" and t[end-1].isspace()): return False
        if not silent: state.push(typ,"",0).content=t[p+len(delim):end]
        state.pos=end+(2 if typ=="wikilink" else 1)
        return True
    return rule

def footnote_rule(state,silent):
    m=re.match(r"\[\^([A-Za-z0-9_.-]+)\](?!:)",state.src[state.pos:])
    if not m:return False
    if not silent:state.push("ad_footnote","",0).content=m[1]
    state.pos+=len(m[0])
    return True

def separate_footnotes(body):
    lines=body.splitlines(keepends=True); kept=[]; defs={}; duplicate=[]; fence=None; i=0
    while i<len(lines):
        line=lines[i]; i+=1
        f=re.match(r"^ {0,3}([~]{3,}|[\x60]{3,})",line)
        if f:
            if fence is None:fence=(f[1][0],len(f[1]))
            elif f[1][0]==fence[0] and len(f[1])>=fence[1]:fence=None
            kept.append(line);continue
        n=re.match(r"^ {0,3}\[\^([A-Za-z0-9_.-]+)\]:[ \t]*(.*)",line) if fence is None else None
        if not n:kept.append(line);continue
        key=n[1]; value=[n[2]]
        while i<len(lines):
            if lines[i].startswith(("    ","\t")):
                value.append(lines[i].lstrip(" \t").rstrip("\n"));i+=1
            elif not lines[i].strip() and i+1<len(lines) and lines[i+1].startswith(("    ","\t")):
                value.append("");i+=1
            else:break
        if key in defs:
            duplicate.append(key)
            defs[key]+="\n\n"+"\n".join(value)
        else:defs[key]="\n".join(value)
    return "".join(kept),defs,duplicate

def math_block(state,start,end,silent):
    pos=state.bMarks[start]+state.tShift[start]; first=state.src[pos:state.eMarks[start]]
    if not first.startswith("$$"): return False
    lines=[first[2:]]
    i=start
    while "$$" not in lines[-1]:
        i+=1
        if i>=end: return False
        lines.append(state.src[state.bMarks[i]:state.eMarks[i]])
    before,_,after=lines[-1].partition("$$")
    if after.strip(): return False
    if silent: return True
    lines[-1]=before
    token=state.push("math_block","",0); token.content="\n".join(lines).strip()
    state.line=i+1
    return True

MD=MarkdownIt("commonmark",{"html":True}).enable(["table","strikethrough"])
MD.inline.ruler.before('escape','ad_math',token_rule('$','math'))
MD.inline.ruler.before('link','ad_wiki',token_rule('[[','wikilink'))
MD.inline.ruler.before('link','ad_footnote',footnote_rule)
MD.block.ruler.before("paragraph","ad_math_block",math_block,{"alt":["paragraph","reference","blockquote","list"]})
def front(raw):
    m=re.match(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)",raw,re.S)
    if not m: return {},raw
    d=yaml.safe_load(m[1]); return d if isinstance(d,dict) else {},raw[m.end():]
def srctext(repo, rev, path):
    return subprocess.check_output(["git","-C",str(repo),"show",f"{rev}:{path}"],text=True)
def url(s):
    return quote(s,safe=":/?&=+#%.,;@!~*'-_")

class RawHTML(HTMLParser):
    # Preserve semantic content, reduce Quartz-specific UI to standard MediaWiki constructs.
    allowed=set("table caption thead tbody tfoot tr td th div p span strong b em i code sup sub ul ol li br hr blockquote h1 h2 h3 h4 h5 h6".split())
    void={"br","hr","img","input"}
    def __init__(self,r):
        super().__init__(convert_charrefs=True); self.r=r; self.out=[]; self.links=[]
    def emit(self,s):
        (self.links[-1][1] if self.links else self.out).append(s)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a":
            if a.get("id"): self.emit(f'<span id="{html.escape(a["id"],quote=True)}"></span>')
            self.links.append((a.get("href",""),[])); return
        if tag=="img":
            self.emit(self.r.image(a.get("src",""),esc(a.get("alt","")))); return
        if tag in {"details","figure","nav","section"}:
            self.emit('\n<div class="mw-collapsible mw-collapsed">\\n'.replace("\\n","\n") if tag=="details" else '\n<div>')
            return
        if tag in {"summary","figcaption"}: self.emit("<p><strong>");return
        if tag not in self.allowed:
            self.r.flag("html_tag",tag); self.emit(esc(self.get_starttag_text())); return
        keep=""
        if tag=="table":
            c="wikitable " + ("infobox" if "infobox" in a.get("class","").split() else "")
            keep=f' class="{c.strip()}" style="width:100%;max-width:100%;overflow-wrap:anywhere;"'
        for k in ("id","colspan","rowspan","scope"):
            if k in a and a[k] is not None: keep+=f' {k}="{html.escape(a[k],quote=True)}"'
        self.emit("<"+("h2" if tag=="h1" else tag)+keep+">")
    def handle_endtag(self,tag):
        if tag=="a":
            if not self.links: self.r.flag("unpaired_html","a"); return
            href,b=self.links.pop(); self.emit(self.r.link(href,"".join(b)));return
        if tag in {"details","figure","nav","section"}: self.emit("</div>\n");return
        if tag in {"summary","figcaption"}: self.emit("</strong></p>");return
        if tag in self.allowed and tag not in self.void: self.emit(f"</{'h2' if tag=='h1' else tag}>")
    def handle_data(self,data): self.emit(esc(data))
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in self.void: self.handle_endtag(tag)
    def handle_comment(self,data):
        if "--" not in data: self.emit("<!--"+data+"-->")
        else: self.r.flag("html_comment","需要检查")
    def result(self):
        while self.links:
            u,b=self.links.pop(); self.r.flag("unclosed_html_href",u); self.emit(''.join(b))
        return ''.join(self.out)

class Renderer:
    def __init__(self,p,paths,assets,mode):
        self.p=p; self.paths=paths; self.assets=assets; self.mode=mode
        self.flags=[]; self.formulas=[]; self.files=[]; self.footnotes={}
    def flag(self,kind,value):
        x={"type":kind,"value":value}
        if x not in self.flags: self.flags.append(x)
    def absolute(self,h):
        here=self.p["old_url"]
        if not urlsplit(here).scheme: here=urljoin(BASE,here)
        source=self.p["path"]
        if source.endswith("/index.md") and not here.endswith("/"):here+="/"
        return urljoin(here,h)
    def target(self,h):
        full=self.absolute(h)
        p=urlsplit(full); match=self.paths.get(local_key(full))
        return full,p,match
    def link(self,h,label):
        raw=html.unescape(h)
        if not raw:return label
        if raw.startswith("#"):
            return f"[[#{unquote(raw[1:])}|{label}]]"
        full,p,match=self.target(raw)
        label=label or esc(raw)
        if p.scheme not in {"http","https"}:
            self.flag("non_http_link",raw)
            return label
        if match:
            fragment=("#"+unquote(p.fragment)) if p.fragment else ""
            if fragment and not re.search(r"[\[\]{}|\r\n]",fragment):
                self.flag("anchor_verify", match+fragment)
            if p.query:self.flag("mapped_query_verify",raw)
            # Do not interpret a leading colon as an interwiki escape accidentally.
            return f"[[{match}{fragment}|{label}]]"
        if p.hostname=="wiki.oreki.net":
            self.flag("unmapped_link",full)
        return f"[{url(full)} {label}]"
    def image(self,h,alt):
        full,p,_=self.target(h); record=self.assets.get(local_key(full) or full)
        if record:
            filename=record["title"].removeprefix("File:").removeprefix("文件:")
            if record.get("import_allowed") is False or record.get("publish_allowed") is False or record.get("status")=="asset_rights_review_required":
                self.flag("file_rights_review",filename); return f"[{url(full)} {alt or esc(filename)}（原站图）]"
            self.files.append(filename)
            return f'<div class="oreki-figure">[[File:{filename}|thumb|alt={alt}|{alt}]]</div>'
        self.flag("unmapped_media",full)
        return self.link(full,alt)
    def maths(self,t,display):
        self.formulas.append(t)
        if self.mode=="native":
            if display:return f'\n\n<div class="oreki-math-display"><math display="block">{t}</math></div>\n\n'
            return f"<math>{t}</math>"
        c=html.escape(t,quote=False).replace("{","&#123;").replace("}","&#125;").replace("[","&#91;").replace("]","&#93;")
        code='<code style="white-space:pre-wrap;overflow-wrap:anywhere;">'+c+'</code>'
        return "\n\n<div class=\"oreki-math-display\">"+code+"</div>\n\n" if display else code
    def raw(self,t):
        p=RawHTML(self);p.feed(t);p.close();return p.result()
    def inline(self,group):
        # Inline raw HTML nodes split by Markdown require one accumulator.
        if any(node.type=="html_inline" for node in group):
            p=RawHTML(self)
            for n in group:
                if n.type=="html_inline":p.feed(n.content)
                else:p.emit(self.n(n))
            p.close(); return p.result()
        return ''.join(self.n(n) for n in group)
    def n(self,n):
        t=n.type
        if t=="inline":return self.inline(n.children)
        if t=="text":return esc(n.content)
        if t=="softbreak":return "\n"
        if t=="hardbreak":return "<br />\n"
        if t=="link":return self.link(n.attrs["href"],self.inline(n.children))
        if t=="image":return self.image(n.attrs["src"],self.inline(n.children) or esc(n.content))
        if t=="wikilink":
            h,_,label=n.content.partition("|")
            if h.startswith("#"):return self.link(h,esc(label or h[1:]))
            full,p,match=self.target(h)
            if match:return self.link(h,esc(label or h))
            self.flag("unmapped_wikilink",h)
            return self.link(h,esc(label or h))
        if t=="ad_footnote":
            if n.content not in self.footnotes:
                self.flag("undefined_footnote",n.content);return esc("[^"+n.content+"]")
            number=list(self.footnotes).index(n.content)+1
            return f"[[#oreki-note-{n.content}|［{number}］]]"
        if t in {"math","math_block"}:return self.maths(n.content,t=="math_block")
        if t in {"html_block","html_inline"}:return self.raw(n.content)
        if t=="code_inline":return "<code>"+esc(n.content)+"</code>"
        if t in {"fence","code_block"}:
            lang=(n.info.strip().split() or [""])[0]
            if not re.fullmatch(r"[\w+\-]{0,36}",lang):lang=""
            src=n.content
            if "</syntaxhighlight" in src.lower():self.flag("code_tag_conflict",lang);src=esc(src)
            attr=f' lang="{lang}"' if lang else ""
            return f'\n<syntaxhighlight{attr}>\n{src}</syntaxhighlight>\n'
        if t=="heading":
            level="="*min(6,int(n.tag[1:])+1)
            return f"\n{level} {self.inline(n.children)} {level}\n"
        if t=="paragraph":return self.inline(n.children)+"\n\n"
        if t=="root":return "".join(self.n(x) for x in n.children)
        if t in {"em","strong","s"}:
            tag={"em":"i","strong":"b","s":"s"}[t]
            return f"<{tag}>{self.inline(n.children)}</{tag}>"
        if t=="hr":return "\n----\n"
        if t in {"bullet_list","ordered_list"}:
            tag="ul" if t=="bullet_list" else "ol"
            start=f' start="{n.attrs["start"]}"' if n.attrs.get("start") else ""
            return f"\n<{tag}{start}>\n"+"".join(self.n(x) for x in n.children)+f"</{tag}>\n"
        if t=="list_item":return "<li>"+''.join(self.n(x) for x in n.children).strip()+"</li>\n"
        if t=="blockquote":return "\n<blockquote>\n"+''.join(self.n(x) for x in n.children)+"</blockquote>\n"
        if t=="table":return '\n<div class="oreki-table-scroll" role="region" aria-label="数据表" tabindex="0" style="overflow-x:auto;">\n{| class="wikitable" style="max-width:100%;overflow-wrap:anywhere;"\n'+''.join(self.n(x) for x in n.children)+"|}\n</div>\n\n"
        if t in {"thead","tbody"}:return ''.join(self.n(x) for x in n.children)
        if t=="tr":return "|-\n"+''.join(self.n(x) for x in n.children)
        if t in {"th","td"}:return ("! " if t=="th" else "| ")+self.inline(n.children).replace("\n"," ")+"\n"
        self.flag("unknown_markdown",t)
        return ''.join(self.n(x) for x in n.children)
    def convert(self,body,meta):
        # The pinned source really contains a malformed placeholder in its homepage
        # repository link. Here only that verified URL is recovered, not other URLs.
        if self.p["path"]=="content/index.md":
            body=body.replace('href="\ue0000\ue001>GitHub 源码仓库', 'href="https://github.com/OrekiDawson/AD-Oreki-Wiki">GitHub 源码仓库')
        for placeholder in sorted(set(re.findall(r"\ue000\d+\ue001",body))):
            self.flag("source_placeholder",placeholder.encode("unicode_escape").decode())
        body,self.footnotes,duplicates=separate_footnotes(body)
        for key in duplicates:self.flag("duplicate_footnote",key)
        r=self.n(SyntaxTreeNode(MD.parse(body)))
        if self.footnotes:
            r+="\n== 注释 ==\n<ol>\n"
            for key,body in self.footnotes.items():
                r+=f'<li><span id="oreki-note-{key}"></span>'+self.n(SyntaxTreeNode(MD.parse(body))).strip()+"</li>\n"
            r+="</ol>\n"
        if self.p["path"]=="content/index.md":
            self.flag("homepage_review","Quartz 专属 CSS 未移植；保留内容，复审 MediaWiki 手机导航")
        links=[f'[{url(self.absolute(self.p["old_url"]))} 原页]',f'[{url(self.p.get("source_attribution_history",HISTORY))} 原作者及贡献历史]']
        if meta.get("original_url"):
            original=meta["original_url"]
            if meta.get("original_revid"):
                original+=("&" if "?" in original else "?")+"oldid="+str(meta["original_revid"])
            links.append(f'[{url(original)} 原版来源与作者历史]')
            if meta.get("original_license_url"):
                links.append(f'[{url(meta["original_license_url"])} {esc(str(meta.get("original_license","原版许可")))}]')
            else:self.flag("original_rights_review",str(meta["original_url"]))
        notice=("本页由原公开 Wiki 转换版式及链接；原作者及贡献者见来源与历史。"
                "本站有权许可的原创文字适用 ["+LICENCE+" CC BY-SA 4.0]；原文另注或第三方素材沿用各自许可。")
        category=[]
        if self.p["path"].startswith("content/player/original/"):category.append("原版 Wiki 译文")
        if self.p["path"].startswith("content/player/"):category.append("玩家专区")
        if self.p["path"].startswith("content/developer/"):category.append("开发者专区")
        return '<div class="oreki-wiki">\n\n'+r.rstrip()+"\n\n== 来源与许可 ==\n"+notice+"\n\n"+" · ".join(links)+"\n\n</div>\n"+"".join(f"\n[[Category:{c}]]" for c in category)+"\n"

def run(args):
    m=json.loads(args.manifest.read_text()); pinned=m["source_sha"]
    if not re.fullmatch(r"[a-f0-9]{40}",pinned):raise SystemExit("Require exact source SHA")
    pages=m["pages"]; assets=m.get("assets",[]); lookup={}; images={}
    for p in pages:
        if not p.get("old_url") or not p.get("title"):raise SystemExit(f"Invalid page mapping {p}")
        aliases=p.get("legacy_urls")or p.get("aliases")or p.get("old_urls")or []
        for u in [p["old_url"],*aliases]:
            if isinstance(u,dict):u=u.get("url")or u.get("old_url")
            if not u:continue
            key=local_key(u) or u
            if key in lookup and lookup[key]!=p["title"]:raise SystemExit(f"Ambiguous map {key}")
            lookup[key]=p["title"]
    for a in assets:
        if a.get("old_url") and a.get("title"):images[local_key(a["old_url"]) or a["old_url"]]=a
    args.output.mkdir(parents=True,exist_ok=True)
    docs=args.output/"pages";docs.mkdir(exist_ok=True)
    reports=[];seen=set()
    for p in pages:
        path=p["path"]
        if not path.startswith("content/") or path.startswith(("content/ai-drafts/","content/private/","content/templates/")) or not path.endswith(".md") or ".." in Path(path).parts:raise SystemExit(f"Excluded path in map: {path}")
        if p["title"] in seen or re.search(r"[\[\]{}|\r\n#]",p["title"]):raise SystemExit(f"Invalid or duplicate title {p['title']}")
        seen.add(p["title"])
        raw=srctext(args.repo,pinned,path)
        meta,body=front(raw)
        if any(meta.get(k) is True for k in ["draft","private","archive"]) or meta.get("publish") is False or path in args.exclude:
            reports.append({"path":path,"title":p["title"],"status":"excluded","reason":"non-public front matter or operator exclusion"})
            continue
        r=Renderer(p,lookup,images,args.math)
        wt=r.convert(body,meta)
        f=(docs/(hashlib.sha256(path.encode()).hexdigest()[:16]+".wiki"))
        f.write_text(wt,encoding="utf-8")
        reports.append({"path":path,"old_url":p["old_url"],"title":p["title"],"output":str(f.relative_to(args.output)),"sha256":sha(wt),"source_sha256":sha(raw),"flags":r.flags,"math_count":len(r.formulas),"math_sha256":[sha(x) for x in r.formulas],"footnote_count":len(r.footnotes),"files":sorted(set(r.files)),"status":"review" if r.flags else "converted"})
    payload={"source_sha":pinned,"math_mode":args.math,"network":"offline","page_count":sum("output" in p for p in reports),"pages":reports}
    (args.output/"conversion.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({k:v for k,v in payload.items() if k!="pages"},ensure_ascii=False))
if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repo",type=Path);ap.add_argument("manifest",type=Path);ap.add_argument("output",type=Path)
    ap.add_argument("--math",choices=["fallback","native"],default="fallback")
    ap.add_argument("--exclude",action="append",default=[])
    run(ap.parse_args())
