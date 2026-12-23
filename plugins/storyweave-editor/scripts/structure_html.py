#!/usr/bin/env python3
"""구조 편집 결과(sw-structure)를 의뢰자용 단일 HTML로 만든다.

사용: python3 structure_html.py <manuscript_dir> [--out report/structure-review.html]
입력: report/structure/{metrics.json, book.json, chapters/*.json}, manifest.json, 플러그인 docs/structure-rubric.md 의 기준 정의
구성: 한눈에 → 장별 성적표(셀에 마우스: 점수 근거, 기준에 마우스: 정의·앵커, 행 클릭: 장 상세로 이동)
      → 약속–이행 → 장 사이 연결 → 약한 장 → 재구성 제안 → 장별 상세 → 평가 기준
"""
import sys, os, re, json, html, datetime

mdir = sys.argv[1]
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(mdir, "report", "structure-review.html")
S = os.path.join(mdir, "report", "structure")
J = lambda p: json.load(open(p, encoding="utf-8"))
metrics = {m["id"]: m for m in J(os.path.join(S, "metrics.json"))["sections"]}
book = J(os.path.join(S, "book.json"))
chd = os.path.join(S, "chapters")
chs = sorted([J(os.path.join(chd, f)) for f in os.listdir(chd) if f.endswith(".json")],
             key=lambda c: int(re.sub(r"\D", "", c["id"]) or 0))
manifest = J(os.path.join(mdir, "manifest.json")) if os.path.exists(os.path.join(mdir, "manifest.json")) else {}

ANCHORS = {
    "core": ("핵심 메시지", "장을 읽고 한 문장으로 남는 것이 있는가", "한 문장으로 정리하기 어렵다", "정리는 되지만 본문에 명시되지 않거나 여러 메시지가 경쟁한다", "한 문장 핵심이 앞부분에 명시되고 끝에서 회수된다"),
    "thesis_link": ("책 주장 기여", "이 장이 책의 핵심 주장을 얼마나 직접 받치는가", "책 주장과 연결이 보이지 않는다", "연결은 되지만 독자가 추론해야 한다", "이 장이 주장의 어느 부분을 증명하는지 분명하다"),
    "support": ("근거 구조", "장의 근거들이 겹치지 않고 빠짐없이 핵심을 받치는가 (MECE)", "근거가 하나뿐이거나 서로 겹친다", "근거 3~5개, 일부 겹치거나 빠짐", "근거가 겹치지 않고 빠짐없이 핵심을 받친다"),
    "evidence": ("주장–근거", "주장마다 자료·출처와 '왜 그 자료가 주장을 받치는가'가 있는가", "주장 대부분이 단언이다", "자료는 있으나 출처·논거가 약하다", "주장마다 자료·출처·논거가 있다"),
    "counter": ("반론·한계", "가장 강한 반론을 다루고 한계를 인정하는가", "반론을 다루지 않는다", "반론을 언급만 한다", "가장 강한 반론을 다루고 한계를 인정한다"),
    "flow": ("장 내부 전개", "문단이 앞 문단을 이어받으며 상황→문제→답으로 흐르는가", "문단 순서를 바꿔도 차이가 없다", "대체로 흐르지만 반복·비약이 있다", "흐름이 분명하고 문단이 앞 문단을 이어받는다"),
    "uniqueness": ("고유성", "저자만 쓸 수 있는 증언·관점이 장의 중심인가", "다른 책에서도 읽을 수 있는 일반론", "일부 고유한 관점·사례", "저자만 쓸 수 있는 증언·관점이 중심이다"),
}
crit = []
for c in book["criteria"]:
    a = ANCHORS.get(c["key"], (c["name"], "", "", "", ""))
    crit.append({"key": c["key"], "name": c["name"], "school": c["school"], "q": a[1], "a1": a[2], "a3": a[3], "a5": a[4]})

chapters = []
for c in chs:
    m = metrics.get(c["id"], {})
    sc = c.get("scores", {})
    vals = [v for v in sc.values() if isinstance(v, (int, float))]
    chapters.append({**c, "avg": round(sum(vals) / len(vals), 1) if vals else None,
                     "m": {k: m.get(k) for k in ("chars", "paras", "footnotes", "numeric_claims", "testimony_paras", "repeat_comments", "length_vs_avg")}})
allv = [v for c in chapters for v in c["scores"].values()]
crit_avg = {k["key"]: round(sum(c["scores"][k["key"]] for c in chapters) / len(chapters), 1) for k in crit}
data = {"title": manifest.get("title") or os.path.basename(os.path.abspath(mdir)), "author": manifest.get("author") or "",
        "date": datetime.date.today().isoformat(), "book": book, "crit": crit, "crit_avg": crit_avg,
        "avg": round(sum(allv) / len(allv), 1), "chapters": chapters}

PAGE = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>원고 구조 리뷰</title>
<style>
:root{--bg:#fbfaf7;--panel:#fff;--ink:#22262b;--muted:#6b7280;--line:#e6e2da;--accent:#1f3b5b;--accent-ink:#fff;--chip:#eef1f5;--chip-ink:#334155;
--s1:#f2c6bf;--s2:#f6dcc2;--s3:#f1eee3;--s4:#d6ead8;--s5:#b7dbbe;--s-ink:#22262b;--tip:#22262b;--tip-ink:#f5f5f4;--good:#2f6b3f;--warn:#9a5b12;--bad:#a23a2c;--hl:#fff3b0}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#15171a;--panel:#1d2024;--ink:#e7e5e1;--muted:#9aa1ab;--line:#2c3036;--accent:#9cc3ea;--accent-ink:#15171a;--chip:#262b31;--chip-ink:#cbd5e1;
--s1:#5a2a25;--s2:#58401f;--s3:#33312a;--s4:#22412b;--s5:#1f5530;--s-ink:#ece9e4;--tip:#e7e5e1;--tip-ink:#15171a;--good:#8fd3a2;--warn:#e8b56e;--bad:#f2a49b;--hl:#4a4320;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#15171a;--panel:#1d2024;--ink:#e7e5e1;--muted:#9aa1ab;--line:#2c3036;--accent:#9cc3ea;--accent-ink:#15171a;--chip:#262b31;--chip-ink:#cbd5e1;
--s1:#5a2a25;--s2:#58401f;--s3:#33312a;--s4:#22412b;--s5:#1f5530;--s-ink:#ece9e4;--tip:#e7e5e1;--tip-ink:#15171a;--good:#8fd3a2;--warn:#e8b56e;--bad:#f2a49b;--hl:#4a4320;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.75 "Pretendard","Noto Sans KR","Apple SD Gothic Neo","Malgun Gothic",sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px}
.wrap{max-width:1120px;margin:0 auto}
.top{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:baseline;justify-content:space-between}
h1{font-size:17px;margin:0}.meta{color:var(--muted);font-size:13px}
nav{display:flex;flex-wrap:wrap;gap:4px;margin-top:8px}
nav a{font-size:13px;color:var(--ink);text-decoration:none;border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:2px 10px}
nav a:hover{border-color:var(--accent)}
main{padding:8px 16px 80px}
section{scroll-margin-top:110px}
h2{font-size:19px;margin:36px 0 6px;text-wrap:balance}h3{font-size:15px;margin:0 0 4px}
.lead{color:var(--muted);margin:0 0 12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:12px 0}
.kpi .n{font-size:28px;font-weight:700;font-variant-numeric:tabular-nums}.kpi .l{color:var(--muted);font-size:13px}
.thesis{border-left:4px solid var(--accent);padding:8px 14px;background:var(--panel);border-radius:0 10px 10px 0;margin:12px 0}
.scroll{overflow-x:auto}
table.sc{border-collapse:separate;border-spacing:4px;min-width:760px;width:100%}
table.sc th{font-size:12px;font-weight:700;padding:4px;vertical-align:bottom;cursor:help}
table.sc th small{display:block;font-weight:400;color:var(--muted)}
table.sc td.lab{font-size:14px;white-space:nowrap;padding-right:8px;cursor:pointer}
table.sc td.lab:hover{color:var(--accent);text-decoration:underline}
td.cell{text-align:center;font-weight:700;border-radius:6px;color:var(--s-ink);font-variant-numeric:tabular-nums;cursor:help;height:34px}
td.c1{background:var(--s1)}td.c2{background:var(--s2)}td.c3{background:var(--s3)}td.c4{background:var(--s4)}td.c5{background:var(--s5)}
td.avg{font-weight:700;text-align:center;font-variant-numeric:tabular-nums}
td.len{font-size:13px;color:var(--muted);white-space:nowrap;text-align:right;font-variant-numeric:tabular-nums}
tr.foot td{font-size:12px;color:var(--muted);text-align:center}
.legend{display:flex;flex-wrap:wrap;gap:10px;font-size:12px;color:var(--muted);margin-top:6px;align-items:center}
.legend i{display:inline-block;width:14px;height:14px;border-radius:3px;vertical-align:-2px;margin-right:3px}
table.t{width:100%;border-collapse:collapse;font-size:14px}
table.t th,table.t td{border-bottom:1px solid var(--line);padding:8px 6px;text-align:left;vertical-align:top}
table.t th{font-size:12px;color:var(--muted);font-weight:600;white-space:nowrap}
.chip{display:inline-block;border-radius:6px;padding:0 7px;font-size:12px;background:var(--chip);color:var(--chip-ink);white-space:nowrap}
.v-ok{color:var(--good);font-weight:700}.v-part{color:var(--warn);font-weight:700}.v-no{color:var(--bad);font-weight:700}
.flow{display:flex;flex-wrap:wrap;align-items:stretch;gap:0;margin:8px 0}
.node{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:6px 10px;font-size:13px;min-width:0}
.link{display:flex;flex-direction:column;align-items:center;justify-content:center;padding:0 6px;font-size:12px;font-weight:700;cursor:help}
.link .bar{width:34px;height:6px;border-radius:3px}
.l1,.l2{background:var(--bad)}.l3{background:var(--warn)}.l4,.l5{background:var(--good)}
.rank{display:grid;gap:8px;margin:0;padding:0;list-style:none;counter-reset:r}
.rank li{display:grid;grid-template-columns:2.2em 1fr;gap:8px;align-items:start}
.rank li::before{counter-increment:r;content:counter(r);font-weight:700;color:var(--accent);font-variant-numeric:tabular-nums;text-align:right}
.props{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}
.prop .act{font-weight:700;color:var(--accent);font-size:13px}
.prop p{margin:4px 0;font-size:14px}.prop .eff{color:var(--good);font-size:13px}
.chap{margin:14px 0}
.chap .hd{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:baseline;justify-content:space-between}
.gt{font-size:16px;font-weight:600;margin:6px 0}
.mini{display:flex;flex-wrap:wrap;gap:4px;margin:6px 0}
.mini span{font-size:12px;border-radius:5px;padding:0 6px;color:var(--s-ink)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px 18px;margin-top:8px}
.grid2>div{min-width:0}
.lbl{font-size:12px;color:var(--muted);font-weight:600;letter-spacing:.02em}
ul.sup{margin:4px 0;padding-left:18px;font-size:14px}
.ftest{margin-top:10px;border-top:1px dashed var(--line);padding-top:8px;font-size:14px}
.flash{outline:3px solid var(--hl);outline-offset:2px;transition:outline-color .6s}
.rub{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:10px}
.rub .card p{margin:4px 0;font-size:13px}
#tip{position:fixed;z-index:10;max-width:340px;background:var(--tip);color:var(--tip-ink);border-radius:8px;padding:8px 10px;font-size:13px;line-height:1.55;pointer-events:none;box-shadow:0 4px 14px rgba(0,0,0,.25)}
#tip b{display:block;margin-bottom:2px}
@media (max-width:700px){.grid2{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
</style></head><body>
<header><div class="wrap"><div class="top"><h1 id="ttl"></h1><span class="meta" id="meta"></span></div>
<nav><a href="#s-sum">한눈에</a><a href="#s-card">장별 성적표</a><a href="#s-prom">약속–이행</a><a href="#s-link">장 사이 연결</a><a href="#s-weak">약한 장</a><a href="#s-prop">재구성 제안</a><a href="#s-chap">장별 상세</a><a href="#s-rub">평가 기준</a></nav></div></header>
<main class="wrap" id="main"></main>
<div id="tip" role="tooltip" hidden></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent),B=D.book,C=D.crit;
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const md=s=>esc(s).replace(/\*\*(.+?)\*\*/g,'<b>$1</b>');
const cls=v=>'c'+Math.max(1,Math.min(5,Math.round(v)));
document.getElementById('ttl').textContent='원고 구조 리뷰 · '+D.title+(D.author?' — '+D.author:'');
document.getElementById('meta').textContent=D.date+' · StoryWeave';
const verdict=v=>/^이행/.test(v)?'v-ok':/^부분/.test(v)?'v-part':/^미이행/.test(v)?'v-no':'';
let h='';
// 한눈에
const weakest=Object.entries(D.crit_avg).sort((a,b)=>a[1]-b[1])[0];
const wname=C.find(c=>c.key===weakest[0]).name;
h+=`<section id="s-sum"><h2>한눈에</h2><div class="thesis"><span class="lbl">책의 핵심 주장</span><br>${esc(B.thesis)}</div>
<div class="kpis"><div class="card kpi"><div class="n">${D.avg}<small style="font-size:14px;color:var(--muted)"> / 5</small></div><div class="l">장 평균 (3 = 장르 평균)</div></div>
<div class="card kpi"><div class="n">${esc(wname)}</div><div class="l">가장 약한 기준 · 평균 ${weakest[1]}</div></div>
<div class="card kpi"><div class="n">${B.restructure.length}건</div><div class="l">재구성 제안</div></div></div>
<div class="card"><p style="margin:0">${md(B.summary)}</p></div></section>`;
// 성적표
h+=`<section id="s-card"><h2>장별 성적표</h2><p class="lead">기준 이름에 마우스를 올리면 정의가, 점수 칸에 올리면 그 점수의 근거가 보입니다. 장 이름을 누르면 상세로 이동합니다.</p><div class="card scroll"><table class="sc"><thead><tr><th></th>`;
C.forEach(c=>h+=`<th data-tip="crit" data-k="${c.key}">${esc(c.name)}<small>${esc(c.school)}</small></th>`);
h+=`<th>평균</th><th style="text-align:right">분량</th></tr></thead><tbody>`;
D.chapters.forEach(ch=>{h+=`<tr><td class="lab" data-go="ch-${ch.id}">${esc(ch.label)}</td>`;
 C.forEach(c=>{const v=ch.scores[c.key];h+=`<td class="cell ${cls(v)}" data-tip="cell" data-ch="${ch.id}" data-k="${c.key}">${v??'–'}</td>`});
 const r=ch.m.length_vs_avg;h+=`<td class="avg">${ch.avg}</td><td class="len">${(ch.m.chars||0).toLocaleString()}자${r?` · ${r}×`:''}</td></tr>`});
h+=`<tr class="foot"><td style="text-align:left">기준 평균</td>${C.map(c=>`<td>${D.crit_avg[c.key]}</td>`).join('')}<td>${D.avg}</td><td></td></tr></tbody></table>
<div class="legend"><span><i style="background:var(--s1)"></i>1 약함</span><span><i style="background:var(--s2)"></i>2</span><span><i style="background:var(--s3)"></i>3 장르 평균</span><span><i style="background:var(--s4)"></i>4</span><span><i style="background:var(--s5)"></i>5 좋은 책 수준</span><span>분량의 × = 장 평균 대비</span></div></div></section>`;
// 약속–이행
h+=`<section id="s-prom"><h2>약속–이행</h2><p class="lead">프롤로그·목차에서 독자에게 약속한 것을 본문이 실제로 지키는지 확인했습니다.</p><div class="card scroll"><table class="t"><tr><th>약속</th><th>이행하는 장</th><th>판정</th></tr>`;
B.promises.forEach(p=>h+=`<tr><td>${esc(p.promise)}</td><td>${p.delivered_in.length?p.delivered_in.map(x=>`<span class="chip">${esc(x.replace('ch','')+'장')}</span>`).join(' '):'—'}</td><td class="${verdict(p.verdict)}">${esc(p.verdict)}</td></tr>`);
h+=`</table></div></section>`;
// 연결
h+=`<section id="s-link"><h2>장 사이 연결</h2><p class="lead">앞 장의 끝이 다음 장의 시작으로 자연스럽게 이어지는지 1~5점으로 보았습니다. 연결선에 마우스를 올리면 근거가 보입니다.</p><div class="card"><div class="flow">`;
B.transitions.forEach((t,i)=>{if(i===0)h+=`<div class="node">${esc(t.from)}</div>`;
 h+=`<div class="link" data-tip="link" data-i="${i}"><span>${t.score}</span><span class="bar l${t.score}"></span></div><div class="node">${esc(t.to)}</div>`});
h+=`</div><table class="t" style="margin-top:10px">${B.transitions.filter(t=>t.score<=3).map(t=>`<tr><td style="white-space:nowrap"><b>${esc(t.from)} → ${esc(t.to)}</b></td><td>${t.score}</td><td>${esc(t.note)}</td></tr>`).join('')}</table>
<p class="lead" style="margin:8px 0 0;font-size:13px">표에는 3점 이하인 연결만 적었습니다.</p></div></section>`;
// 약한 장
h+=`<section id="s-weak"><h2>약한 장</h2><p class="lead">기준 점수와 장끼리 비교를 함께 보아 보강이 가장 필요한 순서로 정리했습니다.</p><div class="card"><ol class="rank">`;
B.weak_ranking.forEach(w=>h+=`<li><div><b>${esc(w.id)}</b><br><span style="font-size:14px">${esc(w.why)}</span></div></li>`);
h+=`</ol></div></section>`;
// 제안
h+=`<section id="s-prop"><h2>재구성 제안</h2><p class="lead">제안일 뿐이며, 진행 여부는 저자와 함께 정합니다. 줄 번호는 현재 원고 기준입니다.</p><div class="props">`;
B.restructure.forEach(r=>h+=`<div class="card prop"><div class="act">${esc(r.action)}${r.line?` <span class="chip">${r.line}행</span>`:''}</div><p><b>${esc(r.target)}</b></p><p>${esc(r.why)}</p><p class="eff">기대 효과: ${esc(r.effect)}</p></div>`);
h+=`</div></section>`;
// 장별 상세
h+=`<section id="s-chap"><h2>장별 상세</h2>`;
D.chapters.forEach(ch=>{const m=ch.m;
 h+=`<div class="card chap" id="ch-${ch.id}"><div class="hd"><h3>${esc(ch.label)}</h3><span class="meta">${(m.chars||0).toLocaleString()}자 · 문단 ${m.paras} · 각주 ${m.footnotes} · 수치 ${m.numeric_claims} · 반복 지적 ${m.repeat_comments}</span></div>
 <div class="mini">${C.map(c=>`<span class="${cls(ch.scores[c.key])}" style="background:var(--s${Math.max(1,Math.min(5,Math.round(ch.scores[c.key])))})" data-tip="cell" data-ch="${ch.id}" data-k="${c.key}">${esc(c.name)} ${ch.scores[c.key]}</span>`).join('')}</div>
 <div class="lbl">핵심 문장 ${ch.stated&&ch.stated.value?`(본문 ${ch.stated.line}행에 명시)`:'(본문에 명시되지 않음 — 편집자가 정리)'}</div><div class="gt">${esc(ch.governing_thought)}</div>
 <div class="lbl">근거 구조</div><ul class="sup">${(ch.supports||[]).map(s=>`<li>${esc(s.point)} <span style="color:var(--muted)">— ${esc(s.evidence)}</span></li>`).join('')}</ul>
 <div class="grid2"><div><div class="lbl">강점</div>${esc(ch.strength)}</div><div><div class="lbl">약점</div>${esc(ch.weakness)}</div></div>
 <div style="margin-top:8px"><div class="lbl">보강 제안</div>${esc(ch.fix)}</div>`;
 const f=ch.first_chapter_test; if(f)h+=`<div class="ftest"><div class="lbl">첫 장 테스트</div><b>독자를 끄는가</b> ${esc(f.hook)}<br><b>왜 중요한가</b> ${esc(f.stakes)}<br><b>책의 질문</b> ${esc(f.question)}<br><b>판정</b> ${esc(f.verdict)}</div>`;
 h+=`</div>`});
h+=`</section>`;
// 기준
h+=`<section id="s-rub"><h2>평가 기준</h2><p class="lead">장마다 일곱 기준을 1·3·5점 기준표로 채점했습니다. 3점은 이 장르의 평균, 5점은 좋은 책 수준입니다. 기준은 글쓰기 학파(School of Thought)의 원칙에서 가져왔습니다.</p><div class="rub">`;
C.forEach(c=>h+=`<div class="card"><h3>${esc(c.name)} <span class="chip">${esc(c.school)}</span></h3><p>${esc(c.q)}</p><p><b>1점</b> ${esc(c.a1)}</p><p><b>3점</b> ${esc(c.a3)}</p><p><b>5점</b> ${esc(c.a5)}</p></div>`);
h+=`</div><p class="lead" style="margin-top:10px">논증파: Toulmin, 『The Craft of Research』 · 구조파: Minto, 『The Pyramid Principle』 · 인지파: Pinker, 『The Sense of Style』 · 각인파: Heath, 『Made to Stick』 · 서사파: Karr, Gornick</p></section>`;
document.getElementById('main').innerHTML=h;
// 툴팁
const tip=document.getElementById('tip');
function show(el){let t='';
 if(el.dataset.tip==='crit'){const c=C.find(x=>x.key===el.dataset.k);t=`<b>${esc(c.name)} · ${esc(c.school)}</b>${esc(c.q)}`}
 else if(el.dataset.tip==='cell'){const ch=D.chapters.find(x=>x.id===el.dataset.ch),c=C.find(x=>x.key===el.dataset.k);t=`<b>${esc(ch.label)} · ${esc(c.name)} ${ch.scores[c.key]}점</b>${esc((ch.score_reasons||{})[c.key]||'')}`}
 else if(el.dataset.tip==='link'){const x=B.transitions[+el.dataset.i];t=`<b>${esc(x.from)} → ${esc(x.to)} · ${x.score}점</b>${esc(x.note)}`}
 if(!t)return;tip.innerHTML=t;tip.hidden=false;const r=el.getBoundingClientRect(),w=Math.min(340,innerWidth-24);
 tip.style.left=Math.min(Math.max(12,r.left),innerWidth-w-12)+'px';let y=r.bottom+8;tip.style.top=y+'px';if(y+tip.offsetHeight>innerHeight-8)tip.style.top=(r.top-tip.offsetHeight-8)+'px'}
document.addEventListener('mouseover',e=>{const el=e.target.closest('[data-tip]');el?show(el):tip.hidden=true});
document.addEventListener('scroll',()=>tip.hidden=true,{passive:true});
document.addEventListener('click',e=>{const g=e.target.closest('[data-go]');if(g){const el=document.getElementById(g.dataset.go);el.scrollIntoView({block:'start'});el.classList.add('flash');setTimeout(()=>el.classList.remove('flash'),1500)}
 const c=e.target.closest('td.cell');if(c){show(c)}});
</script></body></html>"""
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w", encoding="utf-8").write(PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
print(out)
