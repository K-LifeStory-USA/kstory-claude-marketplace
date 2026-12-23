#!/usr/bin/env python3
"""검토용 Diff 페이지 생성 (의뢰자에게 그대로 보낼 수 있는 단일 HTML).

사용:
  python3 diff_html.py <manuscript_dir> [--pair "라벨:ref_A:ref_B" ...] [--out report/review-diff.html]
  --pair 생략 시 커밋 메시지로 기본 3개 비교: 문장 편집 전체(hygiene→humanizer), 언어, Humanizer

구성
- 변경 보기 탭: 문단 단위 나란히, 단어 단위 강조, 수정 이유, 코멘트, 검토함 체크
- 편집 기준 탭: 이 원고에 적용한 학파(School of Thought)와 가중치, 규칙 목록(쉬운 설명·이 원고의 예·적용 건수),
  저자 목소리 보호 원칙, 용어 통일표
- 규칙 칩: 마우스를 올리면 규칙 설명 오버레이, 클릭하면 편집 기준 탭의 해당 규칙으로 이동
데이터: manifest.json, voice.json, glossary.json, findings.jsonl, 플러그인 profiles/
"""
import sys, os, re, json, subprocess, difflib, html, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PROF = os.path.join(HERE, "..", "profiles")
mdir = sys.argv[1]
args = sys.argv[2:]
out = args[args.index("--out") + 1] if "--out" in args else os.path.join(mdir, "report", "review-diff.html")
git = lambda *a: subprocess.run(["git", "-C", mdir, *a], capture_output=True, text=True).stdout
E = html.escape


def jload(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def find_commit(prefix):
    for ln in git("log", "--format=%h %s").splitlines():
        h, s = ln.split(" ", 1)
        if s.startswith(prefix):
            return h
    return None


pairs = []
for i, a in enumerate(args):
    if a == "--pair":
        pairs.append(tuple(args[i + 1].split(":")))
if not pairs:
    hy, la, hu = find_commit("sw-hygiene"), find_commit("sw-language"), find_commit("sw-humanizer")
    if hy and hu:
        pairs.append(("문장 편집 전체", hy, hu))
    if la:
        pairs.append(("문장 다듬기", git("rev-parse", "--short", f"{la}~1").strip(), la))
    if la and hu:
        pairs.append(("기계적 문체 덜어내기", la, hu))

findings = [json.loads(l) for l in open(os.path.join(mdir, "findings.jsonl"), encoding="utf-8") if l.strip()] \
    if os.path.exists(os.path.join(mdir, "findings.jsonl")) else []
manifest = jload(os.path.join(mdir, "manifest.json"), {})
voice = jload(os.path.join(mdir, "voice.json"), {})
glossary = jload(os.path.join(mdir, "glossary.json"), {"terms": []})
rules = jload(os.path.join(PROF, "rules", "common.json"), {"rules": []})["rules"]
schools = {}
sd = os.path.join(PROF, "schools")
if os.path.isdir(sd):
    for f in sorted(os.listdir(sd)):
        s = jload(os.path.join(sd, f))
        if s:
            schools[s["code"]] = s
genre = jload(os.path.join(PROF, "genres", f"{manifest.get('genre')}.json"), {}) if manifest.get("genre") else {}

TOK = re.compile(r"\s+|[^\s]+")


def word_diff(a, b):
    ta, tb = TOK.findall(a), TOK.findall(b)
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    A, B = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        x, y = E("".join(ta[i1:i2])), E("".join(tb[j1:j2]))
        if op == "equal":
            A.append(x); B.append(y)
        else:
            if x: A.append(f"<del>{x}</del>")
            if y: B.append(f"<ins>{y}</ins>")
    return "".join(A), "".join(B)


def split_rules(s):
    return [r for r in (s or "").split(",") if r]


def build(label, ra, rb):
    A = git("show", f"{ra}:manuscript.md").split("\n")
    B = git("show", f"{rb}:manuscript.md").split("\n")
    msgs = git("log", "--format=%s", f"{ra}..{rb}").splitlines()
    stages = {m.group(1) for m in (re.match(r"sw-([a-z-]+)", x) for x in msgs) if m}
    by_line = {}
    for f in findings:
        if f["stage"] in stages and f.get("loc", {}).get("line"):
            by_line.setdefault(f["loc"]["line"], []).append(f)
    heads, cur = {}, ""
    for i, l in enumerate(B, 1):
        if re.match(r"^#{1,2} ", l):
            cur = re.sub(r"^#+\s*", "", l).strip()
        heads[i] = cur
    rows = []
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        for k in range(max(i2 - i1, j2 - j1)):
            a = A[i1 + k] if i1 + k < i2 else ""
            b = B[j1 + k] if j1 + k < j2 else ""
            if a.strip() == b.strip():
                continue
            ln = j1 + k + 1 if j1 + k < j2 else j1 + 1
            da, db = word_diff(a, b)
            fs = by_line.get(ln, [])
            ed = [f for f in fs if f["action"] != "comment"]
            nt = [f for f in fs if f["action"] == "comment"]
            rows.append({"line": ln, "ch": heads.get(ln, ""), "a": da, "b": db,
                         "rules": sorted({r for f in ed for r in split_rules(f.get("rule"))}),
                         "why": [{"r": split_rules(f.get("rule")), "t": E(f.get("reason") or "")} for f in ed][:12],
                         "notes": [{"r": split_rules(f.get("rule")), "t": E(f.get("reason") or "")} for f in nt]})
    changed = {r["line"] for r in rows}
    only = []
    for ln, fs in sorted(by_line.items()):
        cs = [f for f in fs if f["action"] == "comment"]
        if ln not in changed and cs and 0 < ln <= len(B):
            only.append({"line": ln, "ch": heads.get(ln, ""), "text": E(B[ln - 1][:400]),
                         "notes": [{"r": split_rules(f.get("rule")), "t": E(f.get("reason") or "")} for f in cs]})
    return {"label": label, "from": ra, "to": rb, "msgs": msgs, "rows": rows, "only_notes": only}


# ---- 편집 기준 데이터 ----
counts, cand = {}, {}
for f in findings:
    rs = split_rules(f.get("rule"))
    for r in rs:
        counts[r] = counts.get(r, 0) + 1
        b, a = f.get("before"), f.get("after")
        if f["action"] == "suggest" and b and a and len(b) <= 60 and f["stage"] in ("language", "humanizer"):
            # 규칙 하나만 적용된 짧은 수정을 예시로 우선
            cand.setdefault(r, []).append((len(rs), len(b), {"b": E(b), "a": E(a)}))
example = {r: sorted(v, key=lambda x: (x[0], abs(x[1] - 25)))[0][2] for r, v in cand.items()}
weights = dict(genre.get("weights", {}))
weights.update(manifest.get("school_overrides", {}))
guide = {
    "genre": genre.get("name", manifest.get("genre") or ""),
    "subgenre": manifest.get("subgenre") or "",
    "audience": manifest.get("audience") or "",
    "goal": manifest.get("author_goal") or "",
    "override_reason": manifest.get("school_override_reason") or "",
    "schools": [{"code": c, "name": s["name"], "refs": s.get("references", []), "principles": s.get("principles", []),
                 "w": weights.get(c, 0), "base": genre.get("weights", {}).get(c, 0)}
                for c, s in sorted(schools.items(), key=lambda kv: -weights.get(kv[0], 0))],
    "exceptions": [re.sub(r"\b(" + "|".join(schools) + r")\b", lambda m: schools[m.group(1)]["name"], x)
                   for x in genre.get("exceptions", [])] if schools else genre.get("exceptions", []),
    "rules": [{"id": r["id"], "name": r["name"], "layer": r["layer"], "sev": r.get("severity", ""),
               "schools": [schools[c]["name"] for c in r.get("schools", []) if c in schools],
               "explain": r.get("explain", ""), "n": counts.get(r["id"], 0), "ex": example.get(r["id"])} for r in rules],
    "protected": [E(p) for p in voice.get("protected_phrases", [])],
    "signature": voice.get("signature_expressions", []),
    "metaphor": voice.get("dominant_metaphor") or {},
    "glossary": [{"p": t["preferred"], "v": t.get("variants", []), "n": t.get("note", "")} for t in glossary.get("terms", [])],
}

def esc(o):
    if isinstance(o, str):
        return o if ("<del>" in o or "&" in o) else E(o)
    if isinstance(o, list):
        return [esc(x) for x in o]
    if isinstance(o, dict):
        return {k: esc(v) for k, v in o.items()}
    return o


guide = {k: (v if k in ("rules", "protected") else esc(v)) for k, v in guide.items()}
data = {"id": os.path.basename(os.path.abspath(mdir)), "title": manifest.get("title") or "",
        "author": manifest.get("author") or "", "generated": datetime.datetime.now().strftime("%Y-%m-%d"),
        "views": [build(*p) for p in pairs], "guide": guide}

PAGE = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>원고 편집 검토</title>
<style>
:root{--bg:#fbfaf7;--panel:#fff;--ink:#22262b;--muted:#6b7280;--line:#e6e2da;--del-bg:#fde8e6;--del-ink:#9b2c22;--ins-bg:#e3f4e8;--ins-ink:#1d6b3a;--chip:#eef1f5;--chip-ink:#334155;--note:#fff6e0;--note-ink:#7a5410;--accent:#1f3b5b;--accent-ink:#fff;--hl:#fff3b0;--tip:#22262b;--tip-ink:#f5f5f4}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#15171a;--panel:#1d2024;--ink:#e7e5e1;--muted:#9aa1ab;--line:#2c3036;--del-bg:#3a1f1d;--del-ink:#f2a49b;--ins-bg:#16301f;--ins-ink:#9fd9b0;--chip:#262b31;--chip-ink:#cbd5e1;--note:#2e2716;--note-ink:#e8c983;--accent:#9cc3ea;--accent-ink:#15171a;--hl:#4a4320;--tip:#e7e5e1;--tip-ink:#15171a}}
:root[data-theme="dark"]{--bg:#15171a;--panel:#1d2024;--ink:#e7e5e1;--muted:#9aa1ab;--line:#2c3036;--del-bg:#3a1f1d;--del-ink:#f2a49b;--ins-bg:#16301f;--ins-ink:#9fd9b0;--chip:#262b31;--chip-ink:#cbd5e1;--note:#2e2716;--note-ink:#e8c983;--accent:#9cc3ea;--accent-ink:#15171a;--hl:#4a4320;--tip:#e7e5e1;--tip-ink:#15171a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.75 "Pretendard","Noto Sans KR","Apple SD Gothic Neo","Malgun Gothic",sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 16px}
.wrap{max-width:1280px;margin:0 auto}
.top{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:baseline;justify-content:space-between}
h1{font-size:17px;margin:0}.meta{color:var(--muted);font-size:13px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
.tabs{display:flex;gap:4px;flex-wrap:wrap}
button,select,input{font:inherit;font-size:13px}
.tabs button{border:1px solid var(--line);background:var(--panel);color:var(--ink);border-radius:999px;padding:4px 12px;cursor:pointer}
.tabs button[aria-pressed="true"]{background:var(--accent);color:var(--accent-ink);border-color:var(--accent)}
.tabs .sep{width:1px;background:var(--line);margin:0 4px}
select,input[type=search]{border:1px solid var(--line);background:var(--panel);color:var(--ink);border-radius:8px;padding:4px 8px;min-width:0}
input[type=search]{flex:1 1 160px}
.dv{display:contents}.dv[hidden]{display:none}
main{padding:12px 16px 80px}
.stats{color:var(--muted);font-size:13px;margin:4px 0 12px}
.ch{font-weight:700;color:var(--accent);margin:28px 0 8px;font-size:14px}
.row{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:10px 0;overflow:hidden}
.rh{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:6px 12px;border-bottom:1px solid var(--line);font-size:12px;color:var(--muted)}
.chip{background:var(--chip);color:var(--chip-ink);border:0;border-radius:6px;padding:0 6px;font-size:12px;cursor:pointer;line-height:1.7}
.chip:hover,.chip:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.cols{display:grid;grid-template-columns:1fr 1fr}
.cols>div{padding:10px 14px;word-break:keep-all;overflow-wrap:anywhere}
.cols>div+div{border-left:1px solid var(--line)}
.lab{font-size:11px;color:var(--muted);display:block;margin-bottom:2px}
del{background:var(--del-bg);color:var(--del-ink);text-decoration:line-through;border-radius:3px}
ins{background:var(--ins-bg);color:var(--ins-ink);text-decoration:none;border-radius:3px}
.mode-after del{display:none}.mode-after .cols{grid-template-columns:1fr}.mode-after .cols>div:first-child{display:none}.mode-after .cols>div+div{border-left:0}
details{padding:6px 14px;border-top:1px dashed var(--line);font-size:13px;color:var(--muted)}
details summary{cursor:pointer}
.why{margin:4px 0}
.note{background:var(--note);color:var(--note-ink);padding:6px 14px;font-size:13px;border-top:1px solid var(--line)}
.done{opacity:.45}.empty{color:var(--muted);padding:40px 0;text-align:center}
/* guide */
.g h2{font-size:18px;margin:28px 0 6px}.g h3{font-size:15px;margin:18px 0 6px;color:var(--accent)}
.g p.lead{color:var(--muted);margin:0 0 12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:8px 0}
.kv{display:grid;grid-template-columns:max-content 1fr;gap:4px 14px;font-size:14px}.kv dt{color:var(--muted)}.kv dd{margin:0}
.schools{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px}
.dots{letter-spacing:2px;color:var(--accent)}.dots .off{color:var(--line)}
.sname{font-weight:700}.refs{color:var(--muted);font-size:12px}
.sc ul{margin:6px 0 0;padding-left:18px;font-size:13px}
.rtable{width:100%;border-collapse:collapse;font-size:14px}
.rtable th,.rtable td{border-bottom:1px solid var(--line);padding:8px 6px;text-align:left;vertical-align:top}
.rtable th{color:var(--muted);font-weight:600;font-size:12px;white-space:nowrap}
.rtable tr.flash td{background:var(--hl);transition:background .3s}
.rid{font-weight:700;white-space:nowrap}.ex{font-size:13px;margin-top:4px}
.sev{font-size:11px;border-radius:4px;padding:0 5px;background:var(--chip);color:var(--chip-ink);white-space:nowrap}
.cnt{color:var(--muted);white-space:nowrap}
.back{position:fixed;right:16px;bottom:16px;z-index:6;border:0;border-radius:999px;padding:8px 14px;background:var(--accent);color:var(--accent-ink);box-shadow:0 2px 8px rgba(0,0,0,.2);cursor:pointer}
.back[hidden]{display:none}
#tip{position:fixed;z-index:10;max-width:320px;background:var(--tip);color:var(--tip-ink);border-radius:8px;padding:8px 10px;font-size:13px;line-height:1.55;pointer-events:none;box-shadow:0 4px 14px rgba(0,0,0,.25)}
#tip[hidden]{display:none}#tip b{display:block;margin-bottom:2px}#tip small{opacity:.75;display:block;margin-top:4px}
@media (max-width:760px){.cols{grid-template-columns:1fr}.cols>div+div{border-left:0;border-top:1px solid var(--line)}.rtable .hide-m{display:none}}
</style></head><body>
<header><div class="wrap"><div class="top"><h1 id="ttl"></h1><span class="meta" id="gen"></span></div>
<div class="bar"><div class="tabs" id="tabs" role="group" aria-label="보기 선택"></div>
<span class="dv" id="dvctl"><select id="rule" aria-label="규칙 필터"><option value="">모든 규칙</option></select>
<select id="mode" aria-label="보기 방식"><option value="side">나란히</option><option value="after">수정본만</option></select>
<label><input type="checkbox" id="notes"> 코멘트만 있는 문단 포함</label>
<input type="search" id="q" placeholder="본문 검색"></span></div></div></header>
<main class="wrap" id="main"></main>
<button class="back" id="back" hidden>← 변경 보기로 돌아가기</button>
<div id="tip" role="tooltip" hidden></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent),G=D.guide;
const R={};G.rules.forEach(r=>R[r.id]=r);
const SEV={S1:'꼭 고침',S2:'반복되면 고침',S3:'다른 문제와 겹칠 때'};
const $=s=>document.querySelector(s);let cur=0,guide=false,backY=null;
let reviewed={};try{reviewed=JSON.parse(localStorage.getItem('rv-'+D.id)||'{}')}catch(e){}
const save=()=>{try{localStorage.setItem('rv-'+D.id,JSON.stringify(reviewed))}catch(e){}};
$('#ttl').textContent='원고 편집 검토 · '+(D.title||D.id)+(D.author?' — '+D.author:'');$('#gen').textContent=D.generated+' · StoryWeave';
function tabs(){const t=$('#tabs');t.innerHTML='';
 D.views.forEach((v,i)=>{const b=document.createElement('button');b.textContent=v.label+' ('+v.rows.length+')';b.setAttribute('aria-pressed',!guide&&i===cur);b.onclick=()=>{guide=false;cur=i;render();scrollTo(0,0)};t.appendChild(b)});
 const s=document.createElement('span');s.className='sep';t.appendChild(s);
 const g=document.createElement('button');g.textContent='편집 기준';g.setAttribute('aria-pressed',guide);g.onclick=()=>{guide=true;backY=null;render();scrollTo(0,0)};t.appendChild(g);
 $('#dvctl').hidden=guide;}
['rule','mode','notes','q'].forEach(id=>$('#'+id).addEventListener('input',render));
const chip=id=>`<button class="chip" data-rule="${id}" aria-label="${id} ${(R[id]||{}).name||''}">${id}</button>`;
const tagged=x=>(x.r.length?x.r.map(chip).join(' ')+' ':'')+x.t;
function render(){tabs();guide?renderGuide():renderDiff();}
function renderDiff(){
 const v=D.views[cur],rs=new Set();v.rows.forEach(r=>r.rules.forEach(x=>rs.add(x)));
 const sel=$('#rule'),keep=sel.value;sel.innerHTML='<option value="">모든 규칙</option>'+[...rs].sort().map(x=>`<option value="${x}"${x===keep?' selected':''}>${x} ${(R[x]||{}).name||''}</option>`).join('');
 const rule=sel.value,q=$('#q').value.trim(),m=$('#main');m.className='wrap'+($('#mode').value==='after'?' mode-after':'');
 const rows=v.rows.filter(r=>(!rule||r.rules.includes(rule))&&(!q||(r.a+r.b).replace(/<[^>]+>/g,'').includes(q)));
 const extra=$('#notes').checked&&!rule?v.only_notes.filter(r=>!q||r.text.includes(q)):[];
 const all=[...rows.map(r=>({...r,k:'d'})),...extra.map(r=>({...r,k:'n'}))].sort((a,b)=>a.line-b.line);
 const done=all.filter(r=>reviewed[cur+':'+r.line]).length;
 let h=`<p class="stats">바뀐 문단 ${rows.length}개 · 검토함 ${done}/${all.length}<br><del>취소선</del> 지운 부분 · <ins>초록</ins> 새로 넣은 부분 · 규칙 표시(A08 등)에 마우스를 올리면 설명이, 누르면 편집 기준이 열립니다.</p>`,last=null;
 if(!all.length)h+='<p class="empty">조건에 맞는 변경이 없습니다.</p>';
 for(const r of all){
  if(r.ch!==last){h+=`<div class="ch">${r.ch||'(장 정보 없음)'}</div>`;last=r.ch}
  const key=cur+':'+r.line;
  h+=`<section class="row ${reviewed[key]?'done':''}"><div class="rh"><span>${r.line}행</span>${(r.rules||[]).map(chip).join('')}<label style="margin-left:auto"><input type="checkbox" data-k="${key}" ${reviewed[key]?'checked':''}> 검토함</label></div>`;
  if(r.k==='d'){h+=`<div class="cols"><div><span class="lab">수정 전</span>${r.a||'<i>(없음)</i>'}</div><div><span class="lab">수정 후</span>${r.b||'<i>(삭제)</i>'}</div></div>`;
   if(r.why.length)h+=`<details><summary>수정 이유 ${r.why.length}건</summary>${r.why.map(x=>`<div class="why">${tagged(x)}</div>`).join('')}</details>`}
  else h+=`<div class="cols" style="grid-template-columns:1fr"><div>${r.text}</div></div>`;
  if(r.notes&&r.notes.length)h+=r.notes.map(x=>`<div class="note">💬 ${tagged(x)}</div>`).join('');
  h+='</section>'}
 h+=`<details style="border:0;padding:24px 0 0"><summary>기술 정보</summary>${v.from} → ${v.to}<br>${v.msgs.map(x=>x.replace(/</g,'&lt;')).join('<br>')}</details>`;
 m.innerHTML=h;
 m.querySelectorAll('input[data-k]').forEach(c=>c.onchange=()=>{c.checked?reviewed[c.dataset.k]=1:delete reviewed[c.dataset.k];save();render()});
}
function dots(n){return '<span class="dots">'+'●'.repeat(n)+'<span class="off">'+'●'.repeat(Math.max(0,3-n))+'</span></span>'}
function renderGuide(){
 const m=$('#main');m.className='wrap g';
 let h=`<h2>이 원고의 편집 기준</h2><p class="lead">어떤 원칙으로 고쳤는지, 각 표시(A08, N01 등)가 무슨 뜻인지 정리했습니다.</p>
 <div class="card"><dl class="kv"><dt>장르</dt><dd>${G.genre}${G.subgenre?' · '+G.subgenre:''}</dd>${G.audience?`<dt>독자</dt><dd>${G.audience}</dd>`:''}${G.goal?`<dt>책의 목표</dt><dd>${G.goal}</dd>`:''}</dl></div>
 <h3>글쓰기 학파 (School of Thought)</h3><p class="lead">좋은 글에 대한 관점은 학파마다 조금씩 다릅니다. 이 원고의 장르에 맞춰 아래 비중으로 적용했습니다. ●가 많을수록 우선합니다.${G.override_reason?'<br>조정: '+G.override_reason:''}</p><div class="schools">`;
 for(const s of G.schools){h+=`<div class="card sc"><div><span class="sname">${s.name}</span> ${dots(s.w)}${s.w!==s.base?' <span class="sev">조정됨</span>':''}</div><div class="refs">${s.refs.join(' · ')}</div><ul>${s.principles.map(p=>`<li>${p}</li>`).join('')}</ul></div>`}
 h+='</div>';
 if(G.exceptions.length)h+=`<div class="card">${G.exceptions.map(x=>'· '+x).join('<br>')}</div>`;
 h+=`<h3>저자의 목소리를 지키기 위해</h3><div class="card">`;
 if(G.protected.length)h+=`<b>손대지 않은 문장</b><br>${G.protected.map(p=>'“'+p+'”').join('<br>')}<br><br>`;
 if(G.signature.length)h+=`<b>살린 고유 표현</b><br>${G.signature.join(' · ')}<br><br>`;
 if(G.metaphor.frame)h+=`<b>중심 비유</b><br>'${G.metaphor.frame}' — ${G.metaphor.policy||''}`;
 h+='</div>';
 if(G.glossary.length){h+=`<h3>용어 통일</h3><div class="card"><table class="rtable"><tr><th>통일한 표기</th><th>다른 표기</th><th class="hide-m">메모</th></tr>${G.glossary.map(t=>`<tr><td>${t.p}</td><td>${t.v.join(', ')||'—'}</td><td class="hide-m">${t.n||''}</td></tr>`).join('')}</table></div>`}
 h+=`<h3>규칙 목록</h3><p class="lead">건수는 이 원고에서 해당 규칙으로 고치거나 짚은 곳의 수입니다.</p>`;
 const layers=[...new Set(G.rules.map(r=>r.layer))];
 const LN={'위생':'형식 정리','표기':'표기','언어':'문장','반복':'반복','구조':'구조','수사':'비유','Humanizer':'기계적 문체 덜어내기','리니지':'사실·수치 일관성'};
 for(const L of layers){h+=`<div class="card"><b>${LN[L]||L}</b><table class="rtable"><tr><th>규칙</th><th>설명</th><th class="hide-m">근거 학파</th><th>건수</th></tr>`;
  for(const r of G.rules.filter(x=>x.layer===L)){h+=`<tr id="rule-${r.id}"><td><span class="rid">${r.id}</span><br><span class="sev">${SEV[r.sev]||r.sev}</span></td><td><b>${r.name}</b><br>${r.explain}${r.ex?`<div class="ex">이 원고의 예: <del>${r.ex.b}</del> → <ins>${r.ex.a}</ins></div>`:''}</td><td class="hide-m">${r.schools.join(', ')||'공통'}</td><td class="cnt">${r.n||'—'}</td></tr>`}
  h+='</table></div>'}
 m.innerHTML=h;$('#back').hidden=backY===null;
}
function goRule(id){if(!guide){backY=[cur,scrollY]};guide=true;render();$('#back').hidden=backY===null;
 const el=document.getElementById('rule-'+id);if(el){el.scrollIntoView({block:'center'});el.classList.add('flash');setTimeout(()=>el.classList.remove('flash'),1600)}}
$('#back').onclick=()=>{const [c,y]=backY;guide=false;cur=c;backY=null;$('#back').hidden=true;render();scrollTo(0,y)};
const tip=$('#tip');
function showTip(t){const r=R[t.dataset.rule];if(!r)return;tip.innerHTML=`<b>${r.id} · ${r.name}</b>${r.explain}<small>${SEV[r.sev]||''}${r.schools.length?' · '+r.schools.join(', '):''} · 누르면 편집 기준으로 이동</small>`;tip.hidden=false;
 const b=t.getBoundingClientRect(),w=Math.min(320,innerWidth-24);let x=Math.min(Math.max(12,b.left),innerWidth-w-12),y=b.bottom+8;
 tip.style.left=x+'px';tip.style.top=y+'px';const th=tip.offsetHeight;if(y+th>innerHeight-8)tip.style.top=(b.top-th-8)+'px'}
document.addEventListener('mouseover',e=>{const t=e.target.closest('.chip');t?showTip(t):tip.hidden=true});
document.addEventListener('focusin',e=>{const t=e.target.closest('.chip');t?showTip(t):tip.hidden=true});
document.addEventListener('scroll',()=>tip.hidden=true,{passive:true});
document.addEventListener('click',e=>{const t=e.target.closest('.chip');if(t){e.preventDefault();tip.hidden=true;goRule(t.dataset.rule)}});
render();
</script></body></html>"""

os.makedirs(os.path.dirname(out), exist_ok=True)
js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
open(out, "w", encoding="utf-8").write(PAGE.replace("__DATA__", js))
print(json.dumps({"out": out, "views": [(v["label"], len(v["rows"])) for v in data["views"]],
                  "rules": len(guide["rules"]), "schools": len(guide["schools"])}, ensure_ascii=False))
