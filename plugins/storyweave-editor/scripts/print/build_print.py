"""2차 편집본 인쇄용 PDF: 검토 목록(손으로 표시) + 전문(옮겨 옴·편집 초안 상자, 검토 번호 표시).
사용: python3 build_print.py <manuscript.md> <round.json> <fig_dir> <out_dir>
"""
import sys, os, re, json, html, subprocess

MS, RJ, FIGDIR, OUT = sys.argv[1:5]
L = open(MS, encoding="utf-8").read().split("\n")
D = json.load(open(RJ, encoding="utf-8"))
E = lambda s: html.escape(s or "")
secs = D["sections"]

def sec_title(ln):
    t = None
    for s in secs:
        if s["start"] <= ln: t = s["title"]
    return t or ""

def short(t, n=46):
    t = re.sub(r"\s+", " ", t or "").strip()
    return t if len(t) <= n else t[:n] + "…"

# ---------------- 검토 항목 ----------------
items = []          # dict(id, grp, title, where, body(html), opts, lines, anchors=[line], key)
tags = {}           # line -> [(id, label, key)]
def tag(line, iid, label, key=None):
    if line: tags.setdefault(line, []).append((iid, label, key))

def find_lines(pred, lo=1, hi=None):
    hi = hi or len(L)
    return [i for i in range(lo, hi + 1) if pred(L[i - 1])]

# 기본 정보
it = D["intake"]
items.append({"id": "I1", "ref": "intake", "grp": "need", "kind": "intake", "title": "책 기본 정보 확인", "where": "",
              "fields": [("제목", it["title"]), ("장르", "정책 논픽션"), ("세부 장르", it["subgenre"]), ("독자", it["audience"]),
                         ("이 책으로 이루고 싶은 것", it["goal"]), ("꼭 지켜야 할 표현", it["protected"] or "(없음 — 있으면 적어 주세요)")]})

# 질문
qa = {}
qa["q6"] = find_lines(lambda s: "지경학" in s and not s.startswith("[^"))
qa["q7"] = find_lines(lambda s: re.match(r"^\|\s*2029", s) is not None)
qa["q8"] = find_lines(lambda s: "표 4-1" in s)
for n, q in enumerate(D["questions"], 1):
    iid = f"Q{n}"
    lines = qa.get(q["id"], [])
    items.append({"id": iid, "ref": q["id"], "grp": "need", "kind": "q", "title": q["q"], "ctx": q["ctx"], "anchors": lines[:1]})
    for ln in lines: tag(ln, iid, "질문 · " + short(q["q"], 34), {"q6": "지경학", "q7": "2029", "q8": "표 4-1"}.get(q["id"]))

# 편집 초안 / 옮긴 곳
props = D["structure"]["proposals"]
mk_item = {}
dn = mn = 0
for p in props:
    if p["kind"] == "draft":
        dn += 1; iid = f"D{dn}"
    else:
        mn += 1; iid = f"M{mn}"
    mk_item[p["id"]] = iid
    line = p["line"]
    items.append({"id": iid, "ref": p["id"], "grp": "need" if p["kind"] == "draft" else "opt", "kind": "draft" if p["kind"] == "draft" else "moved",
                  "title": p["title"], "prev": p.get("prev", ""), "did": p.get("did", []), "from": p.get("from", ""),
                  "ask": p.get("ask", ""), "anchors": [line] if line else []})
    if p["kind"] != "draft" and not any(l == line for l in [0]):
        # 표시 주석이 없는 옮기기(6장 분리, 목차)는 해당 줄에 꼬리표
        has_mk = any(b.get("mk", {}) and b["mk"]["id"] == p["id"] for s in secs for b in s["blocks"])
        if not has_mk and line: tag(line, iid, "옮기기·나누기 · " + short(p["title"], 34))

# 꼭 확인 / 고친 곳
K = [c for c in D["confirms"] if c["need"]]
C = [c for c in D["checks"]] + [c for c in D["confirms"] if not c["need"]]
fallback = {"e-s-0004": next((p["line"] for p in props if p["id"] == "s-0004"), None),
            "e-s-0009": (find_lines(lambda s: s.startswith("우리는 지금 AI(인공지능)라는")) or [None])[0],
            "e-s-0002": next((p["line"] for p in props if p["id"] == "s-0002"), None)}
def add_conf(c, iid, grp):
    lines = [l["line"] for l in c["locs"]]
    keys = [l["key"] for l in c["locs"]]
    if not lines:
        fb = next((v for k, v in fallback.items() if c["id"].startswith(k)), None)
        if fb: lines, keys = [fb], [None]
    items.append({"id": iid, "ref": c["id"], "grp": grp, "kind": "conf", "title": c["title"], "found": c["found"], "fix": c["fix"], "ask": c.get("ask", ""),
                  "n": c.get("n", 1), "anchors": lines[:1], "deleted": c["fix"] == "삭제"})
    for ln, k in zip(lines, keys): tag(ln, iid, ("꼭 확인 · " if grp == "need" else "고친 곳 · ") + short(c["title"], 34), k)
for n, c in enumerate(K, 1): add_conf(c, f"K{n}", "need")

# 그림
for n, f in enumerate(D["figures"], 1):
    iid = f"F{n}"
    items.append({"id": iid, "ref": f["id"], "grp": "need", "kind": "fig", "title": f"{f['num']} {f['title']}", "anchors": [f["line"]]})
    tag(f["line"], iid, "그림 확인 · " + f["num"])

for n, c in enumerate(C, 1): add_conf(c, f"C{n}", "opt")

for x in items:
    x["where"] = sec_title(x["anchors"][0]) if x.get("anchors") else x.get("where", "")

# 번호를 본문 순서대로 다시 매긴다 (D1이 D4보다 앞쪽에 오도록)
ren = {}
for pre in "QDMKFC":
    xs = [x for x in items if x["id"][0] == pre and x["id"][1:].isdigit()]
    xs.sort(key=lambda x: (x["anchors"][0] if x.get("anchors") else 10**6))
    for n, x in enumerate(xs, 1): ren[x["id"]] = f"{pre}{n}"
for x in items: x["id"] = ren.get(x["id"], x["id"])
tags = {ln: [(ren.get(i, i), lab, k) for i, lab, k in tg] for ln, tg in tags.items()}
mk_item = {k: ren.get(v, v) for k, v in mk_item.items()}

# ---------------- 원고 → 마크다운(표시 포함) ----------------
out = list(L)
ins_before = {}
# 꼬리표: 블록 시작 줄 앞에 넣고, 핵심어는 밑줄 강조
for ln, tg in tags.items():
    st = ln
    if out[ln - 1].lstrip().startswith("|"):
        while st > 1 and out[st - 2].lstrip().startswith("|"): st -= 1
    for iid, label, key in tg:
        ins_before.setdefault(st, []).append(f'<div class="tag"><b>검토 {iid}</b> {E(label)}</div>')
        if key and key in out[ln - 1] and "<mark>" not in out[ln - 1]:
            out[ln - 1] = out[ln - 1].replace(key, f"<mark>{key}</mark>", 1)

open_re = re.compile(r'^<!--\s*sw:(draft|moved)\s+(\S+)(?:\s+from="([^"]*)")?\s*-->\s*$')
close_re = re.compile(r"^<!--\s*/sw:(draft|moved)\s*-->\s*$")
cur = None
for i, s in enumerate(out):
    m = open_re.match(s)
    if m:
        t, pid, frm = m.group(1), m.group(2), m.group(3) or ""
        iid = mk_item.get(pid, "")
        cur = (t, iid)
        lab = (f'<b>편집 초안 · 검토 {iid}</b><span>편집자가 쓴 초안입니다. 저자 확인 전까지 확정하지 않습니다.</span>' if t == "draft"
               else f'<b>옮겨 옴 · 검토 {iid}</b><span>{E(frm)}에서 옮긴 부분입니다.</span>')
        out[i] = f'\n::: {{.box .{t}}}\n<div class="boxh">{lab}</div>\n'
        continue
    if close_re.match(s) and cur:
        out[i] = f'\n<div class="boxf">▲ 여기까지 · 검토 {cur[1]}</div>\n:::\n'
        cur = None
res = []
for i, s in enumerate(out, 1):
    for h in ins_before.get(i, []): res += ["", h, ""]
    res.append(s)
md = "\n".join(res)
md = re.sub(r"\n---\n", "\n\n* * *\n\n", md)
md = re.sub(r"\]\((?:[^)]*/)?_attachments/([^)]+)\)", lambda m: f"]({FIGDIR}/{m.group(1)})", md)
# 프롤로그 앞 차례 이전까지는 그대로. 장 단위 쪽 나눔은 CSS에서.
open(os.path.join(OUT, "body.md"), "w", encoding="utf-8").write(md)
body = subprocess.run(["pandoc", "-f", "markdown+fenced_divs-yaml_metadata_block-multiline_tables-simple_tables-implicit_figures",
                       "-t", "html5", "--wrap=none", os.path.join(OUT, "body.md")],
                      capture_output=True, text=True).stdout
body = body.replace('<section id="footnotes" class="footnotes footnotes-end-of-document" role="doc-endnotes">',
                    '<section id="footnotes" class="footnotes" role="doc-endnotes"><h1 class="fnh">각주</h1>')

# ---------------- 검토 목록 HTML ----------------
def boxes(*opts): return '<div class="opts">' + "".join(f'<span class="cb">□ {E(o)}</span>' for o in opts) + "</div>"
def lines(n): return '<div class="wl"></div>' * n
def page_ref(x): return f'<span class="pg" data-id="{x["id"]}">본문 ___쪽</span>' if x.get("anchors") else ""
def card(x):
    h = f'<div class="it {x["kind"]}"><div class="ih"><span class="no">{x["id"]}</span><b class="tt">{E(x["title"])}</b></div>'
    meta = " · ".join(v for v in [x.get("where", ""), page_ref(x)] if v)
    if meta: h += f'<div class="meta">{meta}</div>'
    k = x["kind"]
    if k == "intake":
        h += '<table class="ft">' + "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td><td class="fx">□ 맞음&nbsp;&nbsp;□ 고침:</td></tr>' for a, b in x["fields"]) + "</table>"
        h += boxes("이 내용이 맞아요") + lines(2)
    elif k == "q":
        h += f'<div class="ctx">{E(x["ctx"])}</div><div class="lab">답변</div>' + lines(4)
    elif k == "draft":
        h += f'<div class="ctx">1차 답변: {E(x["prev"])}. {E(x["ask"])}</div>' + boxes("이대로 좋아요", "고쳐 주세요", "빼 주세요") + '<div class="lab">고칠 점 · 더할 기억이나 자료</div>' + lines(4)
    elif k == "moved":
        d = " ".join(x["did"]) or (x["from"] + "에서 옮겼습니다." if x["from"] else "")
        h += f'<div class="ctx">{E(d)}</div>' + boxes("확인했어요", "다시 봐 주세요") + lines(1)
    elif k == "conf":
        if x["found"]: h += f'<div class="ba"><span class="bl">{"지운 내용" if x["deleted"] else "전"}</span><s>{E(short(x["found"], 300))}</s></div>'
        if not x["deleted"]: h += f'<div class="ba"><span class="bl">후</span>{E(short(x["fix"], 300))}</div>'
        if x["n"] > 1: h += f'<div class="meta">같은 수정 {x["n"]}곳</div>'
        if x["ask"]: h += f'<div class="ctx">{E(x["ask"])}</div>'
        if x["grp"] == "need": h += boxes("그대로 좋아요", "되돌려 주세요", "의견") + lines(2)
        else: h += boxes("확인", "다시 봐 주세요") + lines(1)
    elif k == "fig":
        h += boxes("이 그림으로 할게요", "다시 만들어 주세요") + '<div class="lab">바꿀 점</div>' + lines(2)
    return h + "</div>"

need = [x for x in items if x["grp"] == "need"]
opt = [x for x in items if x["grp"] == "opt"]
order = {"intake": 0, "q": 1, "draft": 2, "conf": 3, "fig": 4}
num = lambda x: int(x["id"][1:]) if x["id"][1:].isdigit() else 0
need.sort(key=lambda x: (order[x["kind"]], num(x)))
opt.sort(key=num)
optM = [x for x in opt if x["kind"] == "moved"]; optC = [x for x in opt if x["kind"] == "conf"]
ttl = D["meta"]["title"]

cover = f'''<section class="cover">
<div class="kick">STORYWEAVE · 저자 검토 · 2차 편집본</div>
<h1 class="ct">{E(ttl)}</h1>
<div class="ca">{E(D["meta"]["author"])} 지음</div>
<div class="cd">2026년 11월 · 인쇄용 검토본</div>
<div class="how"><h2>이 책자를 보시는 법</h2>
<ol>
<li><b>앞쪽 「검토 목록」</b>에 고르실 것을 모았습니다. 각 항목의 □에 표시하시고, 빈 줄에 의견을 적어 주세요.</li>
<li>항목마다 <b>본문 몇 쪽</b>인지 적어 두었습니다. 본문에서도 같은 <b>검토 번호</b>(예: <b>D1</b>)로 표시했습니다.</li>
<li>본문에서 편집자가 새로 쓴 초안과 옮긴 부분은 아래처럼 <b>테두리 상자</b>로 묶었습니다. 상자 끝의 「▲ 여기까지」까지가 해당 부분입니다.</li>
<li>표시해 주신 내용은 나중에 편집자와 함께 앱에 옮겨 적으면 됩니다.</li>
</ol>
<div class="box draft demo"><div class="boxh"><b>편집 초안 · 검토 D1</b><span>편집자가 쓴 초안 — 이중 테두리</span></div><p>저자 확인 전까지 확정하지 않는 문단입니다.</p><div class="boxf">▲ 여기까지 · 검토 D1</div></div>
<div class="box moved demo"><div class="boxh"><b>옮겨 옴 · 검토 M2</b><span>다른 장에서 옮긴 부분 — 굵은 테두리</span></div><p>문장은 그대로 두고 위치만 옮긴 문단입니다.</p><div class="boxf">▲ 여기까지 · 검토 M2</div></div>
<div class="tag"><b>검토 C3</b> 고친 곳 · 1차 답변대로 고친 문장 (고친 말에는 <mark>밑줄</mark>)</div>
</div>
<div class="sum"><b>꼭 고르실 것 {len(need)}건</b> — 기본 정보 1 · 질문 {sum(1 for x in need if x["kind"]=="q")} · 편집 초안 {sum(1 for x in need if x["kind"]=="draft")} · 꼭 확인 {sum(1 for x in need if x["kind"]=="conf")} · 그림 {sum(1 for x in need if x["kind"]=="fig")}<br>
<span>선택 확인 {len(opt)}건 — 옮긴 곳 {len(optM)} · 1차 답변대로 고친 곳 {len(optC)}. 문장 다듬기는 1차에서 마무리했습니다.</span></div>
</section>'''

listing = f'''<section class="list"><h1 class="lh">검토 목록 ① 꼭 고르실 것 <small>{len(need)}건</small></h1>
{"".join(card(x) for x in need)}</section>
<section class="list"><h1 class="lh">검토 목록 ② 확인만 해 주셔도 되는 것 <small>{len(opt)}건 · 선택</small></h1>
<p class="lead">1차에 "이렇게 해 주세요"라고 하신 대로 반영한 곳입니다. 다시 봐야 할 곳에만 표시해 주셔도 됩니다.</p>
<h2 class="lg">옮기기·나누기·합치기</h2>{"".join(card(x) for x in optM)}
<h2 class="lg">1차 답변대로 고친 곳</h2>{"".join(card(x) for x in optC)}</section>'''

css = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "print.css"), encoding="utf-8").read()
doc = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{E(ttl)} — 2차 편집본</title><style>{css}</style></head>
<body>{cover}{listing}<section class="ms"><h1 class="bh">본문 전체 · 2차 편집본</h1>{body}</section></body></html>'''
open(os.path.join(OUT, "print.html"), "w", encoding="utf-8").write(doc)
json.dump([x["id"] for x in items if x.get("anchors")], open(os.path.join(OUT, "ids.json"), "w"))
json.dump([{"no": x["id"], "item": x["ref"], "kind": x["kind"], "title": x["title"]} for x in items], open(os.path.join(OUT, "items.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(need), len(opt), len(tags))
