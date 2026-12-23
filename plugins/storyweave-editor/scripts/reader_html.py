#!/usr/bin/env python3
"""원고 최종본을 읽기용 단일 HTML로 변환 (그림은 data URI로 내장).

사용: python3 reader_html.py <manuscript_dir> [--out report/reader.html] [--attach <dir>] [--fragment]
  --fragment  doctype/head 없이 본문 조각만 출력 (Artifact 게시용)
"""
import sys, os, re, base64, html, datetime
import markdown

mdir = sys.argv[1]
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
out = arg("--out", os.path.join(mdir, "report", "reader.html"))
att = arg("--attach", os.path.join(mdir, "_attachments"))
frag = "--fragment" in sys.argv
src = open(os.path.join(mdir, "manuscript.md"), encoding="utf-8").read()

# 그림: ![alt](_attachments/x.svg) → figure + data URI
def fig(m):
    alt, path = m.group(1), m.group(2)
    p = os.path.join(att, os.path.basename(path))
    if not os.path.exists(p):
        return f'\n<p class="missing">[{html.escape(alt)} — 이미지 없음]</p>\n'
    b64 = base64.b64encode(open(p, "rb").read()).decode()
    mime = "image/svg+xml" if p.endswith(".svg") else "image/png"
    return (f'\n<figure><div class="figbox"><img alt="{html.escape(alt)}" src="data:{mime};base64,{b64}"></div>'
            f'<figcaption>{html.escape(alt)}</figcaption></figure>\n')
src = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", fig, src)
# 빈 각주 정의는 렌더러가 깨지지 않게 표시
src = re.sub(r"^\[\^(\d+)\]:\s*$", r"[^\1]: (내용 미기재)", src, flags=re.M)

md = markdown.Markdown(extensions=["tables", "footnotes", "toc", "sane_lists"],
                       extension_configs={"toc": {"toc_depth": "1-2", "slugify": lambda v, s: "s-" + re.sub(r"\W+", "-", v).strip("-")[:40]},
                                          "footnotes": {"BACKLINK_TEXT": "↩"}})
body = md.convert(src)
body = re.sub(r"<table>", '<div class="tw"><table>', body).replace("</table>", "</table></div>")

def toc_items(tokens, depth=0):
    s = ""
    for t in tokens:
        name = re.sub(r"<[^>]+>", "", t["name"])
        s += f'<li class="d{t["level"]}"><a href="#{t["id"]}">{html.escape(html.unescape(name))}</a></li>'
        if t["level"] < 2:
            s += toc_items(t["children"], depth + 1)
    return s
toc = toc_items(md.toc_tokens)
today = datetime.date.today().isoformat()

CSS = """
:root{--bg:#faf8f4;--panel:#fff;--ink:#1f1d1a;--sub:#6b665e;--line:#e6e1d8;--acc:#9a4b1f;--accbg:#f6ece4;--note:#f3f1ec}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#17161a;--panel:#201f24;--ink:#ebe8e2;--sub:#a29d94;--line:#34323a;--acc:#e09a6c;--accbg:#2c241f;--note:#26252b}}
:root[data-theme="dark"]{--bg:#17161a;--panel:#201f24;--ink:#ebe8e2;--sub:#a29d94;--line:#34323a;--acc:#e09a6c;--accbg:#2c241f;--note:#26252b}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:64px}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Noto Serif KR","Apple SD Gothic Neo",serif;line-height:1.85;font-size:17px;word-break:keep-all;overflow-wrap:anywhere}
header.top{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:10px 16px;display:flex;gap:12px;align-items:center;font-family:system-ui,sans-serif}
header.top .t{font-weight:700;font-size:15px;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
header.top .m{font-size:12px;color:var(--sub)}
button{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--panel);color:var(--ink);border-radius:8px;padding:6px 10px;cursor:pointer}
.wrap{display:grid;grid-template-columns:260px minmax(0,1fr);max-width:1180px;margin:0 auto}
nav.toc{position:sticky;top:52px;height:calc(100vh - 52px);overflow:auto;padding:20px 12px 40px 16px;border-right:1px solid var(--line);font-family:system-ui,sans-serif;font-size:13.5px;line-height:1.5}
nav.toc ul{list-style:none;margin:0;padding:0}
nav.toc li a{display:block;padding:4px 8px;border-radius:6px;color:var(--sub);text-decoration:none}
nav.toc li.d1 a{color:var(--ink);font-weight:600;margin-top:8px}
nav.toc li.d2 a{padding-left:18px}
nav.toc li a:hover,nav.toc li a.on{background:var(--accbg);color:var(--acc)}
main{padding:28px 48px 120px;max-width:820px;min-width:0}
.cover{border-bottom:1px solid var(--line);margin-bottom:24px;padding-bottom:16px;font-family:system-ui,sans-serif}
.cover .k{font-size:12px;letter-spacing:.08em;color:var(--acc);font-weight:700}
.cover h1{font-size:30px;margin:6px 0 4px;border:0;padding:0}
.cover p{margin:0;color:var(--sub);font-size:14px}
h1{font-size:26px;line-height:1.4;margin:72px 0 20px;padding-top:12px;border-top:3px solid var(--acc)}
h2{font-size:21px;line-height:1.45;margin:48px 0 14px;color:var(--acc)}
h3{font-size:18px;margin:32px 0 10px}
h4{font-size:16px;margin:24px 0 8px;color:var(--sub)}
p{margin:0 0 1.05em}
a{color:var(--acc)}
blockquote{margin:1.2em 0;padding:12px 18px;background:var(--note);border-left:4px solid var(--acc);border-radius:0 8px 8px 0;color:var(--ink)}
blockquote p:last-child{margin:0}
.tw{overflow-x:auto;margin:1.2em 0;border:1px solid var(--line);border-radius:8px;background:var(--panel)}
table{border-collapse:collapse;width:100%;font-family:system-ui,sans-serif;font-size:14px;line-height:1.55}
th,td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top;min-width:90px}
th{background:var(--note);font-weight:700}
tr:last-child td{border-bottom:0}
figure{margin:1.8em 0}
.figbox{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;overflow-x:auto}
.figbox img{display:block;max-width:100%;height:auto;margin:0 auto;min-width:520px}
figcaption{font-family:system-ui,sans-serif;font-size:13px;color:var(--sub);text-align:center;margin-top:8px}
hr{border:0;border-top:1px solid var(--line);margin:2.2em 0}
ul,ol{padding-left:1.4em}
code{font-size:.9em;background:var(--note);padding:1px 4px;border-radius:4px}
sup a{text-decoration:none;font-family:system-ui,sans-serif;font-size:11px;padding:0 2px}
.footnote{font-size:14px;line-height:1.65;color:var(--sub);margin-top:64px}
.footnote::before{content:"각주";display:block;font-size:22px;font-weight:700;color:var(--ink);border-top:3px solid var(--acc);padding-top:12px;margin-bottom:12px}
.footnote hr{display:none}
.footnote li{margin-bottom:6px}
.missing{color:var(--sub);font-style:italic}
#tocbtn{display:none}
@media (max-width:860px){
 .wrap{grid-template-columns:minmax(0,1fr)}
 nav.toc{position:fixed;top:52px;left:0;width:min(86vw,320px);background:var(--panel);z-index:6;transform:translateX(-105%);transition:transform .2s;box-shadow:0 8px 30px rgba(0,0,0,.2)}
 nav.toc.open{transform:none}
 #tocbtn{display:inline-block}
 main{padding:20px 16px 100px}
 body{font-size:16px}
 h1{font-size:22px}
}
"""
JS = """
const nav=document.querySelector('nav.toc'),btn=document.getElementById('tocbtn');
btn.onclick=()=>nav.classList.toggle('open');
nav.addEventListener('click',e=>{if(e.target.tagName==='A')nav.classList.remove('open')});
const th=document.getElementById('theme');
th.onclick=()=>{const r=document.documentElement,d=r.dataset.theme||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');r.dataset.theme=d==='dark'?'light':'dark';try{localStorage.setItem('th',r.dataset.theme)}catch(e){}};
try{const s=localStorage.getItem('th');if(s)document.documentElement.dataset.theme=s}catch(e){}
const links=[...nav.querySelectorAll('a')],map=new Map(links.map(a=>[a.getAttribute('href').slice(1),a]));
const io=new IntersectionObserver(es=>{es.forEach(e=>{if(e.isIntersecting){links.forEach(a=>a.classList.remove('on'));const a=map.get(e.target.id);if(a){a.classList.add('on');a.scrollIntoView({block:'nearest'})}}})},{rootMargin:'0px 0px -75% 0px'});
document.querySelectorAll('main h1[id],main h2[id]').forEach(h=>io.observe(h));
"""
page = f"""<title>대한민국 경제항로 원고</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>{CSS}</style>
<header class="top"><button id="tocbtn" aria-label="목차">☰ 목차</button><span class="t">대한민국 경제항로 — 편집 반영 원고</span><span class="m">{today}</span><button id="theme" aria-label="화면 모드">◐</button></header>
<div class="wrap"><nav class="toc"><ul>{toc}</ul></nav>
<main><div class="cover"><div class="k">STORYWEAVE · 편집 반영본</div><h1>대한민국 경제항로</h1><p>포퓰리즘을 넘어 AI 지능형 복지국가로 · 지금까지의 편집 단계(위생·계보·사실·구조·문장·인간화·도해)가 모두 반영된 최종본입니다.</p></div>
{body}
</main></div>
<script>{JS}</script>
"""
if not frag:
    page = f'<!doctype html><html lang="ko"><head><meta charset="utf-8">{page.split("</style>",1)[0]}</style></head><body>{page.split("</style>",1)[1]}</body></html>'
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w", encoding="utf-8").write(page)
print(out, len(page))
