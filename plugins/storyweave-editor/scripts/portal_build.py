#!/usr/bin/env python3
"""sw-portal: 원고 폴더 → 저자 검토 포털 데이터(round.json) + 그림 파일.

사용: python3 portal_build.py <manuscript_dir> [--out <dir>]   (기본: <manuscript_dir>/portal/build)

입력
  manuscript.md, manifest.json, findings.jsonl, _attachments/*.svg
  report/structure/{book.json, metrics.json, chapters/*.json}
  portal/state.json      편집자가 관리하는 단계·회차 상태
  portal/overrides.json  저자용 문구(확인 항목·재구성 제안·질문)
출력
  <out>/round.json, <out>/fig/*.svg

포털 페이지(portal/index.html)는 round.json을 읽어 그리고, 저자의 결정은 Artifact db의
decisions 컬렉션에 저장한다. 회수는 portal_pull.py.
"""
import sys, os, re, json, glob, shutil, hashlib, datetime

mdir = sys.argv[1]
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
out = arg("--out", os.path.join(mdir, "portal", "build"))
P = lambda *a: os.path.join(mdir, *a)
jload = lambda p, d=None: json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d

L = open(P("manuscript.md"), encoding="utf-8").read().split("\n")
manifest = jload(P("manifest.json"), {})
state = jload(P("portal", "state.json"), {})
RND = state.get("round", {})
ov = jload(P(RND["overrides"]) if RND.get("overrides") else P("portal", "overrides.json"), {})
ov1 = jload(P("portal", "overrides.json"), {})
R2 = bool(RND.get("edits"))          # 2차 이후: 확인 카드를 편집 기록에서 만든다
F = [json.loads(l) for l in open(P("findings.jsonl"), encoding="utf-8") if l.strip()]
RULES = {r["id"]: r for r in jload(os.path.join(os.path.dirname(__file__), "..", "profiles", "rules", "common.json"), {"rules": []})["rules"]}

# 편집 표시 주석: <!-- sw:draft s-0001 --> … <!-- /sw:draft -->, <!-- sw:moved s-0003 from="4장 끝" --> … <!-- /sw:moved -->
MK, _cur = {}, None
for _i, _l in enumerate(L, 1):
    _m = re.match(r'^<!--\s*sw:(draft|moved)\s+(\S+)(?:\s+from="([^"]*)")?\s*-->\s*$', _l)
    if _m: _cur = {"t": _m.group(1), "id": _m.group(2), "from": _m.group(3) or ""}; L[_i - 1] = ""; continue
    if re.match(r"^<!--\s*/sw:(draft|moved)\s*-->\s*$", _l): _cur = None; L[_i - 1] = ""; continue
    if _cur and _l.strip(): MK[_i] = _cur

def cl(s):
    s = re.sub(r"\[\^\d+\]", "", s or "")
    s = re.sub(r"\*\*|</?b>|</?font[^>]*>", "", s)
    s = s.replace("\\", "")
    return re.sub(r"\s+", " ", s).strip()
def strip_lines_refs(s):
    return re.sub(r"\s*\((?:L\d+[^)]*)\)", "", s or "").strip()
def is_table(s): return s.lstrip().startswith("|")
def is_sep(s): return bool(re.match(r"^\s*\|[\s\-:|]+\|?\s*$", s))
def cells(s): return [cl(c) for c in s.strip().strip("|").split("|")]

# ---------- 섹션 나누기 ----------
heads = [(i + 1, l) for i, l in enumerate(L) if re.match(r"^#\s", l) or re.match(r"^##\s*제\s*\d+\s*장", l)]
sections, pend = [], None
for k, (ln, h) in enumerate(heads):
    end = (heads[k + 1][0] - 1) if k + 1 < len(heads) else len(L)
    title = cl(h.lstrip("#"))
    m = re.search(r"제\s*(\d+)\s*장", h)
    if re.match(r"^#\s*PART", h):
        pend = ln; continue
    sid = "ch" + m.group(1) if m and h.startswith("##") else re.sub(r"\W+", "-", title)[:24]
    if re.match(r"^#\s*프롤로그", h): sid = "prologue"
    if re.match(r"^#\s*에필로그", h): sid = "epilogue"
    if re.match(r"^#\s*차례", h): sid = "toc"
    sections.append({"id": sid, "title": title, "start": pend or ln, "end": end, "part": cl(L[pend - 1].lstrip("#")) if pend else None})
    pend = None
# 부록·참고문헌은 하나로 묶기
merged = []
for s in sections:
    if merged and not (s["id"].startswith("ch") or s["id"] in ("prologue", "epilogue", "toc")) and merged[-1]["id"] == "back":
        merged[-1]["end"] = s["end"]; continue
    if not (s["id"].startswith("ch") or s["id"] in ("prologue", "epilogue", "toc")):
        s = dict(s, id="back", title="참고문헌·색인·부록")
    merged.append(s)
sections = merged
sec_of = lambda ln: next((s["id"] for s in sections if s["start"] <= ln <= s["end"]), None)

# ---------- 문장 제안 → 줄 위치 찾기 ----------
def locate(text, near, lo=1, hi=None):
    hi = hi or len(L)
    best = None
    for i in range(lo, hi + 1):
        if text in cl(L[i - 1]):
            if best is None or abs(i - near) < abs(best - near): best = i
    return best

TXT = [f for f in F if f["stage"] in ("language", "humanizer") and f["action"] == "suggest" and f.get("after")]
by_line = {}
for f in TXT:
    a = cl(f["after"])
    if len(a) < 2: continue
    ln = locate(a, f["loc"].get("line", 0))
    if ln: by_line.setdefault(ln, []).append((a, f))

def rule_meta(rid):
    first = (rid or "").split(",")[0]
    r = RULES.get(first, {})
    school = "인간화" if first.startswith("A") else {"N": "우리말파", "S": "우리말파", "R": "간결파", "M": "문장미학파", "C": "인지파"}.get(first[:1], "")
    return r.get("name", first), school, r.get("explain", "")

def segs_for(ln):
    t = cl(L[ln - 1])
    t = re.sub(r"^[-*]\s+", "• ", t)
    hits = []
    for a, f in by_line.get(ln, []):
        i = t.find(a)
        if i >= 0: hits.append((i, i + len(a), f, a))
    hits.sort(key=lambda h: (h[0], -(h[1] - h[0])))
    out, pos = [], 0
    for i, j, f, a in hits:
        if i < pos: continue
        if i > pos: out.append(t[pos:i])
        name, school, explain = rule_meta(f["rule"])
        out.append({"id": f["id"], "st": f["stage"], "rule": f["rule"], "name": name, "school": school,
                    "before": cl(f["before"]), "after": a, "why": f.get("reason") or explain})
        pos = j
    out.append(t[pos:])
    return [s for s in out if s != ""]

FIG_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
def blocks(s0, s1):
    bl = _blocks(s0, s1)
    for b in bl:
        if b["line"] in MK: b["mk"] = MK[b["line"]]
    return bl
def _blocks(s0, s1):
    bl, i = [], s0
    while i <= s1:
        s = L[i - 1]
        if not s.strip() or s.strip() == "---" or re.match(r"^\[\^\d+\]:", s) or s.startswith("*그림"):
            i += 1; continue
        m = FIG_RE.search(s)
        if m:
            bl.append({"k": "fig", "id": os.path.splitext(os.path.basename(m.group(2)))[0], "line": i}); i += 1; continue
        if is_table(s):
            rows, a = [], i
            while i <= s1 and is_table(L[i - 1]):
                if not is_sep(L[i - 1]): rows.append(cells(L[i - 1]))
                i += 1
            bl.append({"k": "t", "rows": rows, "line": a}); continue
        hm = re.match(r"^(#{1,6})\s*(.*)", s)
        if hm:
            bl.append({"k": "h", "lv": len(hm.group(1)), "text": cl(hm.group(2)), "line": i}); i += 1; continue
        if re.match(r"^\s*>", s): s = re.sub(r"^\s*>\s?", "", s)
        bl.append({"k": "p", "segs": segs_for(i), "line": i}); i += 1
    return bl

# ---------- 섹션별 원고 + 편집자 메모 ----------
NOTES = [f for f in F if f["stage"] in ("language", "humanizer") and f["action"] == "comment"]
def note_para(f, bl):
    """메모가 가리키는 문단: 메모 속 인용구('…')가 가장 많이 들어 있는 문단, 없으면 줄 번호가 가장 가까운 문단"""
    near = f["loc"].get("line", 0)
    quotes = [q for q in re.findall(r"['‘\"“]([^'’\"”]{2,40})['’\"”]", f.get("reason") or "") if len(q.strip()) >= 2]
    paras = [b for b in bl if b["k"] in ("p", "h", "t")]
    if not paras: return None
    def score(b):
        t = cl(L[b["line"] - 1])
        return (sum(1 for q in quotes if q in t), -abs(b["line"] - near))
    best = max(paras, key=score)
    if score(best)[0] == 0:
        best = min(paras, key=lambda b: abs(b["line"] - near))
    return best["line"]

secs = []
for s in sections:
    bl = blocks(s["start"], s["end"])
    notes = [{"id": f["id"], "rule": f["rule"], "name": rule_meta(f["rule"])[0], "text": strip_lines_refs(f["reason"]), "line": f["loc"].get("line"), "pl": note_para(f, bl)}
             for f in NOTES if sec_of(f["loc"].get("line", 0)) == s["id"]]
    nchg = sum(1 for b in bl if b["k"] == "p" for x in b["segs"] if isinstance(x, dict))
    secs.append({"id": s["id"], "title": s["title"], "part": s["part"], "start": s["start"], "blocks": bl, "notes": notes, "n": nchg})

# ---------- 그림 ----------
os.makedirs(os.path.join(out, "fig"), exist_ok=True)
figs = []
for i, l in enumerate(L, 1):
    m = FIG_RE.search(l)
    if not m: continue
    src = P(m.group(2)) if not os.path.isabs(m.group(2)) else m.group(2)
    if not os.path.exists(src) and "_attachments/" in m.group(2):      # Obsidian 보관함 기준 경로
        src = P("_attachments", m.group(2).split("_attachments/", 1)[1])
    fid = os.path.splitext(os.path.basename(src))[0]
    if os.path.exists(src):
        shutil.copyfile(src, os.path.join(out, "fig", os.path.basename(src)))
    num = re.match(r"(그림\s*[\d\-]+)\s*(.*)", m.group(1))
    figs.append({"id": fid, "num": num.group(1) if num else m.group(1), "title": (num.group(2) if num else ""), "src": "fig/" + os.path.basename(src),
                 "sec": sec_of(i), "line": i, "exists": os.path.exists(src)})

# ---------- 확인 항목(일관성·사실) ----------
def ctx_blocks(near, key):
    ln = locate(key, near) or near
    s0 = ln
    if is_table(L[ln - 1]):
        while s0 > 1 and is_table(L[s0 - 2]): s0 -= 1
    # 위로: 가까운 제목 또는 문단 2개
    a, got = s0 - 1, 0
    while a > 1 and got < 2:
        if L[a - 1].startswith("#"): break
        if L[a - 1].strip() and not is_table(L[a - 1]): got += 1
        a -= 1
    b, got = ln + 1, 0
    while b <= len(L) and is_table(L[b - 1]): b += 1
    while b <= len(L) and got < 2:
        if L[b - 1].startswith("#") and got: break
        if L[b - 1].strip() and not is_table(L[b - 1]): got += 1
        b += 1
    bl = blocks(max(1, a), min(len(L), b))
    for x in bl:
        if x["k"] == "p": x["text"] = "".join(t if isinstance(t, str) else t["after"] for t in x.pop("segs"))
    return ln, bl

checks, covered = [], set()
EDITS = []
for ep in RND.get("edits", []):
    EDITS += jload(P(ep), [])
def edit_stage(src):
    if src.startswith("fmt"): return "lin"          # 형식 수정은 일관성 확인 탭의 "고친 곳"으로
    if src.startswith("f"): return "fact"
    if src.startswith("l") or src in ("q4", "hyg"): return "lin"
    return "struct"
def edit_key(e):
    a = e.get("after") or ""
    if a.lstrip().startswith("|"):
        bc, ac = cells(e.get("before") or "|"), cells(a)
        diff = [c for c in ac if c and c not in bc]
        return max(diff or ac, key=len)[:40]
    a = cl(a)
    return a[:40] if a else ""
R2_CONFIRM = []          # 2차 확인 카드 (일관성·사실·구조)
if R2:
    grp = {}
    for e in EDITS:
        if e.get("kind") in ("split", "move", "merge", "draft") or e["src"] == "hyg": continue
        k = (e["src"], e.get("why", ""))
        grp.setdefault(k, []).append(e)
    for n, ((src, why), es) in enumerate(grp.items(), 1):
        locs = []
        for e in es:
            key = edit_key(e) or cl(e.get("anchor", ""))[:40]
            if not key: continue
            ln = locate(key, e.get("line") or 1)
            if not ln: continue
            ln, bl = ctx_blocks(ln, key)
            locs.append({"where": next((s["title"] for s in sections if s["id"] == sec_of(ln)), "원고"), "key": key, "line": ln, "ctx": bl})
        conf = any(e.get("confirm") for e in es)
        cid = "e-" + src + "-" + str(n)
        rowtxt = lambda s: " · ".join(c for c in cells(s) if c) if (s or "").lstrip().startswith("|") else cl(s)
        found = " / ".join(dict.fromkeys(rowtxt(e.get("before") or "")[:160] for e in es if e.get("before")))
        fix = " / ".join(dict.fromkeys(rowtxt(e.get("after") or "")[:160] for e in es if e.get("after"))) or "삭제"
        R2_CONFIRM.append({"id": cid, "stage": edit_stage(src), "src": src, "kind": "confirm", "need": conf,
                           "where": locs[0]["where"] if locs else "원고", "title": why, "found": found, "fix": fix,
                           "ask": next((e.get("ask") for e in es if e.get("ask")), ""), "n": len(es), "locs": locs})
    checks = [c for c in R2_CONFIRM if c["stage"] in ("lin", "fact")]
for c in ([] if R2 else ov.get("checks", [])):
    covered.update(c.get("covers", []))
    locs = []
    for l in c["locs"]:
        ln, bl = ctx_blocks(l.get("near", 1), l["key"])
        locs.append({"where": l["where"], "key": l["key"], "line": ln, "ctx": bl})
    checks.append({k: c[k] for k in ("id", "stage", "where", "title", "found", "fix")} | {"locs": locs, "covers": c.get("covers", [])})
for f in ([] if R2 else F):
    if f["stage"] in ("lineage", "factcheck") and f["id"] not in covered:
        key = cl(f.get("before"))[:40] or "?"
        ln, bl = ctx_blocks(f["loc"].get("line", 1), key)
        checks.append({"id": f["id"], "stage": "lin" if f["stage"] == "lineage" else "fact", "where": next((s["title"] for s in sections if s["id"] == sec_of(ln)), ""),
                       "title": strip_lines_refs(f["reason"]), "found": cl(f.get("before")), "fix": f.get("after") or "편집자가 근거 자료에 맞춰 고칩니다.",
                       "locs": [{"where": "원고", "key": key, "line": ln, "ctx": bl}], "covers": [f["id"]]})

# ---------- 형식 정리 ----------
groups = {}
for f in F:
    if f["stage"] in ("hygiene", "numbering"):
        for r in f["rule"].split(","):
            g = groups.setdefault(r, {"rule": r, "name": RULES.get(r, {}).get("name", r), "explain": RULES.get(r, {}).get("explain", ""), "fixed": 0, "open": 0})
            g["fixed" if f["action"].startswith("autofix") else "open"] += 1
open_items = [{"id": f["id"], "where": next((s["title"] for s in sections if s["id"] == sec_of(f["loc"].get("line", 0))), ""), "text": cl(f.get("before"))[:120], "reason": f["reason"]}
              for f in F if f["stage"] in ("hygiene", "numbering") and f["action"] in ("report",)]

# ---------- 구조 ----------
sdir = P("report", "structure")
book = jload(os.path.join(sdir, "book.json"), {})
metrics = jload(os.path.join(sdir, "metrics.json"), {"sections": []})
mlen = {s["id"]: s.get("length_vs_avg") for s in metrics["sections"]}
crit = [c["name"] for c in book.get("criteria", [])]
ckeys = [c["key"] for c in book.get("criteria", [])]
def first_sent(t):
    t = strip_lines_refs(t)
    return re.split(r"(?<=[다요])\.\s", t)[0].rstrip(".") + "."
chap = {}
for fp in sorted(glob.glob(os.path.join(sdir, "chapters", "*.json"))):
    d = json.load(open(fp, encoding="utf-8"))
    sc = [d["scores"][k] for k in ckeys]
    chap[d["id"]] = {"label": next((s["title"] for s in sections if s["id"] == d["id"]), d["label"]), "scores": sc,
                     "avg": round(sum(sc) / len(sc), 1), "len": mlen.get(d["id"]), "good": first_sent(d.get("strength", "")), "bad": first_sent(d.get("weakness", "")),
                     "core": strip_lines_refs(d.get("governing_thought", ""))}
props = []
PREV = {d["item"]: d for d in jload(P("portal", "rounds", RND.get("prev", "r1"), "decisions.json"), [])} if R2 else {}
PREV_LAB = {"yes": "이렇게 해 주세요", "hold": "논의 필요", "no": "그대로 둘게요", "mat": "자료를 드릴게요", "draft": "초안을 써 주세요"}
for f in F:
    if f["stage"] == "structure":
        o = (ov1 if R2 else ov).get("proposals", {}).get(f["id"], {})
        if R2:
            lines = sorted(l for l, m in MK.items() if m["id"] == f["id"])
            se = [e for e in EDITS if e["src"] == f["id"]]
            if not lines:
                for e in se:
                    a = cl(e.get("anchor") or e.get("after") or "")[:40]
                    ln = locate(a, 1) if a else None
                    if ln: lines.append(ln)
            rng, a0 = [], None
            for l in lines:
                if a0 is not None and l - rng[-1][1] <= 3: rng[-1][1] = l
                else: rng.append([l, l])
                a0 = l
            tg = list(dict.fromkeys(sec_of(l) for l in lines if sec_of(l))) or o.get("targets", [])
            pd = PREV.get(f["id"], {}).get("choice")
            kind = "draft" if any(MK.get(l, {}).get("t") == "draft" for l in lines) else ("moved" if pd == "yes" else "none")
            frm = next((MK[l]["from"] for l in lines if MK.get(l, {}).get("from")), "")
            props.append({"id": f["id"], "action": o.get("action", f.get("after")), "title": o.get("title", f.get("before")), "why": o.get("why", ""),
                          "effect": o.get("effect", ""), "targets": tg, "line": lines[0] if lines else 0, "ranges": rng, "kind": kind,
                          "prev": PREV_LAB.get(pd, ""), "from": frm, "did": [e.get("why", "") for e in se if e.get("kind") != "draft"],
                          "ask": next((e.get("ask") for e in se if e.get("kind") == "draft"), "")})
            continue
        rng = [[int(a), int(b or a)] for a, b in re.findall(r"L(\d+)(?:\s*[–~-]\s*L?(\d+))?", (f.get("before") or "") + " " + (f.get("reason") or ""))]
        ln = f["loc"].get("line", 0)
        if not rng and ln: rng = [[ln, ln]]
        props.append({"id": f["id"], "action": o.get("action", f.get("after")), "title": o.get("title", f.get("before")), "why": o.get("why", strip_lines_refs(f["reason"])),
                      "effect": o.get("effect", ""), "targets": o.get("targets", [sec_of(ln)]), "line": ln, "ranges": rng,
                      "kind": "add" if o.get("action", "") == "보강" else "move"})
num = lambda lab: "prologue" if "프롤로그" in lab else ("epilogue" if "에필로그" in lab else ("ch" + re.sub(r"\D", "", lab) if "장" in lab else lab))
trans = {}
for t in book.get("transitions", []):
    trans[num(t["from"])] = {"score": t["score"], "note": strip_lines_refs(t["note"]).replace(" — ", ". ")}
mp = []
for s in sections:
    if s["id"] in ("toc", "back"): continue
    if s["part"]: mp.append({"k": "part", "label": s["part"]})
    mp.append({"k": "ch" if s["id"] in chap else "pe", "id": s["id"], "label": s["title"]})
    for g in ([] if R2 else ov.get("ghosts", [])):
        if g["after"] == s["id"]: mp.append({"k": "ghost", "id": g["id"], "label": g["label"]})
chap_paras = {}
for s in secs:
    if s["id"] in chap or s["id"] in ("prologue", "epilogue"):
        chap_paras[s["id"]] = [{"line": b["line"], "text": "".join(x if isinstance(x, str) else x["after"] for x in b["segs"])} for b in s["blocks"] if b["k"] == "p"]

# ---------- 접수 ----------
toc = [{"id": s["id"], "title": s["title"], "chars": sum(len(cl(L[i - 1])) for i in range(s["start"], s["end"] + 1))} for s in sections if s["id"] != "toc"]
intake = {"title": manifest.get("title", ""), "author": manifest.get("author", ""), "genre": manifest.get("genre", ""), "subgenre": manifest.get("subgenre", ""),
          "audience": manifest.get("audience", ""), "goal": manifest.get("author_goal", ""), "source": manifest.get("source", ""),
          "registered": manifest.get("registered", ""), "protected": ", ".join(jload(P("voice.json"), {}).get("protected_phrases", [])[:8]), "toc": toc}

past = {}
if R2:
    from collections import Counter
    pc = Counter((d["kind"], d.get("choice")) for d in PREV.values())
    past = {"label": next((r.get("label") for r in state.get("past_rounds", []) if r.get("id") == RND.get("prev")), ""), "decisions": len(PREV),
            "acc": pc[("change", "acc")], "rej": pc[("change", "rej")], "edit": pc[("change", "edit")], "notes": pc[("note", "ok")] + pc[("note", "fix")]}
def base_blob():
    """항목의 줄 번호가 가리키는 원고(기준본)의 Git blob. 앱이 이것과 지금 원고의 차이로 항목 자리를 옮긴다."""
    import subprocess
    try:
        r = subprocess.run(["git", "-C", mdir, "hash-object", "-w", "manuscript.md"], capture_output=True, text=True)
        return {"blob": r.stdout.strip()} if r.returncode == 0 and r.stdout.strip() else {}
    except Exception:
        return {}
data = {
    "meta": {"base": base_blob(), "id": manifest.get("id"), "title": manifest.get("title", ""), "author": manifest.get("author", ""), "round": state.get("round", {}),
             "generated": datetime.datetime.now().isoformat(timespec="minutes"), "past_rounds": state.get("past_rounds", [])},
    "stages": state.get("stages", []),
    "intake": intake,
    "hygiene": {"groups": sorted(groups.values(), key=lambda g: -(g["fixed"] + g["open"])), "open": open_items},
    "checks": checks,
    "structure": {"thesis": book.get("thesis", ""), "summary": strip_lines_refs(re.sub(r"\*\*", "", book.get("summary", ""))), "criteria": crit,
                  "chapters": chap, "map": mp, "transitions": trans, "proposals": props, "paras": chap_paras},
    "questions": ov.get("questions", []),
    "confirms": [c for c in R2_CONFIRM if c["stage"] == "struct"],
    "past": past,
    "sections": secs,
    "figures": figs,
}
os.makedirs(out, exist_ok=True)
s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
open(os.path.join(out, "round.json"), "w", encoding="utf-8").write(s)
print(json.dumps({"out": out, "bytes": len(s.encode()), "sections": len(secs), "changes": sum(x["n"] for x in secs),
                  "notes": sum(len(x["notes"]) for x in secs), "checks": len(checks), "props": len(props), "figs": len(figs),
                  "unplaced": len(TXT) - sum(len(v) for v in by_line.values())}, ensure_ascii=False))
