#!/usr/bin/env python3
"""sw-portal 회수: 저자 포털의 결정(db decisions) → 원고 반영 + 편집자용 회신 리포트.

사용: python3 portal_pull.py <manuscript_dir> <decisions> [--round r1] [--commit]
  <decisions>  ArtifactData list(out_dir=...)로 받은 폴더(…/decisions/*.json) 또는 JSON 배열 파일
  --commit     원고 폴더가 git이면 "user-edit:" 커밋 (그 전에 git status가 깨끗해야 함)

반영하는 것 (원고 직접 수정)
  change  rej → 원래 표현으로 되돌림, edit → 저자 문장으로 교체, acc → 그대로
  para    구조 진단 원문 패널에서 저자가 고친 문단 → 해당 줄 교체(원문이 그대로일 때만)
리포트로 넘기는 것 (편집자가 다음 회차에 처리)
  check(일관성·사실), prop(재구성), q(질문), fig(그림), note(편집자 메모), intake(기본 정보)
출력
  manuscript.md (수정), report/author-reply-<round>.md, portal/rounds/<round>/decisions.json
"""
import sys, os, re, json, glob, subprocess, datetime

mdir, src = sys.argv[1], sys.argv[2]
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
rid = arg("--round")
P = lambda *a: os.path.join(mdir, *a)
jload = lambda p, d=None: json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d

# ---------- 결정 읽기 ----------
raw = []
if os.path.isdir(src):
    for fp in sorted(glob.glob(os.path.join(src, "**", "*.json"), recursive=True)):
        raw.append(json.load(open(fp, encoding="utf-8")))
else:
    raw = json.load(open(src, encoding="utf-8"))
    if isinstance(raw, dict): raw = raw.get("documents") or raw.get("docs") or list(raw.values())
D = []
for r in raw:
    d = r.get("data", r) if isinstance(r, dict) else None
    if d and d.get("item"): D.append(d)
state = jload(P("portal", "state.json"), {})
rid = rid or state.get("round", {}).get("id", "r1")
D = [d for d in D if d.get("round") == rid]
by = {d["item"]: d for d in D}
kinds = {}
for d in D: kinds.setdefault(d.get("kind"), []).append(d)

L = open(P("manuscript.md"), encoding="utf-8").read().split("\n")
F = {json.loads(l)["id"]: json.loads(l) for l in open(P("findings.jsonl"), encoding="utf-8") if l.strip()}
ov = jload(P("portal", "overrides.json"), {})
round_data = jload(P("portal", "build", "round.json"), {})

def cl(s):
    s = re.sub(r"\[\^\d+\]", "", s or ""); s = re.sub(r"\*\*|</?b>|</?font[^>]*>", "", s); s = s.replace("\\", "")
    return re.sub(r"\s+", " ", s).strip()
def locate_raw(text, near):
    """원문 줄에서 text(그대로 또는 서식 제거 후)를 찾는다 → (줄번호, 원문 속 실제 문자열)"""
    best = None
    for i, line in enumerate(L, 1):
        if text in line: cand = (i, text)
        elif text in cl(line):
            # 서식 기호를 허용하는 정규식으로 원문 속 실제 구간을 찾는다
            pat = r"(?:\*\*|</?b>|\\)?".join(re.escape(ch) for ch in text)
            m = re.search(pat, line)
            if not m: continue
            cand = (i, m.group(0))
        else: continue
        if best is None or abs(cand[0] - near) < abs(best[0] - near): best = cand
    return best

log = {"applied": [], "skipped": []}
# ---------- 문장 결정 ----------
for d in kinds.get("change", []):
    f = F.get(d["item"]); ch = d.get("choice")
    if not f or ch == "acc" or ch is None: continue
    after, before = f.get("after") or "", f.get("before") or ""
    new = before if ch == "rej" else (d.get("text") or "").strip()
    if not new: continue
    hit = locate_raw(after, f["loc"].get("line", 0)) or locate_raw(cl(after), f["loc"].get("line", 0))
    if not hit:
        log["skipped"].append((d["item"], ch, "원고에서 제안 문장을 찾지 못함")); continue
    ln, seg = hit
    L[ln - 1] = L[ln - 1].replace(seg, new, 1)
    log["applied"].append((d["item"], ch, ln, seg[:40], new[:40]))
# ---------- 문단 직접 수정 ----------
for d in kinds.get("para", []):
    t = (d.get("text") or "").strip(); orig = d.get("orig") or ""
    if not t: continue
    ln = d.get("line")
    idx = ln if ln and 0 < ln <= len(L) and cl(L[ln - 1]).replace("• ", "") .startswith(orig[:30]) else None
    if not idx:
        idx = next((i for i, line in enumerate(L, 1) if cl(line) == orig), None)
    if not idx:
        log["skipped"].append((d["item"], "para", "원래 문단이 바뀌어 찾지 못함")); continue
    if cl(L[idx - 1]) != orig and not cl(L[idx - 1]).startswith(orig[:30]):
        log["skipped"].append((d["item"], "para", "원래 문단과 달라 덮어쓰지 않음")); continue
    L[idx - 1] = t
    log["applied"].append((d["item"], "para", idx, orig[:40], t[:40]))

open(P("manuscript.md"), "w", encoding="utf-8").write("\n".join(L))

# ---------- 회신 리포트 ----------
checks = {c["id"]: c for c in round_data.get("checks", [])} or {c["id"]: c for c in ov.get("checks", [])}
checks.update({c["id"]: c for c in round_data.get("confirms", [])})
props = {p["id"]: p for p in round_data.get("structure", {}).get("proposals", [])}
qs = {q["id"]: q for q in (round_data.get("questions") or ov.get("questions", []))}
figs = {f["id"]: f for f in round_data.get("figures", [])}
notes = {n["id"]: n for s in round_data.get("sections", []) for n in s.get("notes", [])}
C = lambda k: kinds.get(k, [])
cnt = lambda k, v: sum(1 for d in C(k) if d.get("choice") == v)
R = [f"# 저자 회신 — {rid}", "", f"- 회수: {datetime.datetime.now():%Y-%m-%d %H:%M} · 결정 {len(D)}건",
     f"- 문장: 좋아요 {cnt('change','acc')} · 원래대로 {cnt('change','rej')} · 직접 고침 {cnt('change','edit')} → 원고 반영 {sum(1 for a in log['applied'] if a[1] in ('rej','edit'))}건",
     f"- 문단 직접 수정 {len([d for d in C('para') if d.get('text')])} · 반영 못 함 {len(log['skipped'])}", ""]
def bq(t):
    return "\n".join("  > " + x for x in (t or "").strip().splitlines())
def sec(title, rows):
    if rows: R.extend([f"## {title}", ""] + rows + [""])
lab = {"ok": "이대로 고쳐 주세요", "keep": "원문 유지", "ans": "직접 답함", "yes": "이렇게 해 주세요", "hold": "논의 필요", "no": "반영 안 함", "re": "다시 만들기", "fix": "의견", "mat": "자료를 드림", "draft": "초안을 써 주세요"}
sec("일관성·사실 확인 (편집자 처리)", [f"- **{checks.get(d['item'],{}).get('title',d['item'])}** — {lab.get(d.get('choice'),d.get('choice'))}"
    + (f" · 처리: {checks.get(d['item'],{}).get('fix','')}" if d.get("choice") == "ok" else "") + ("\n" + bq(d['text']) if d.get("text") else "") for d in C("check")])
sec("편집자 수정 확인 (2차 이후)", [f"- **{checks.get(d['item'],{}).get('title',d['item'])}** — {({'ok':'확인함','re':'다시 봐 달라고 함','undo':'되돌려 달라고 함'}).get(d.get('choice'),d.get('choice'))}" + ("\n" + bq(d['text']) if d.get("text") else "") for d in C("check2")])
PLAB = dict(lab, ok="이대로 좋아요", fix="고쳐 주세요", no="그대로 둘게요 / 빼 주세요")
sec("재구성 제안", [f"- [{PLAB.get(d.get('choice'), d.get('choice'))}] {props.get(d['item'],{}).get('title',d['item'])}" + ("\n" + bq(d['text']) if d.get("text") else "") for d in C("prop")])
sec("저자 답변", [f"- **{qs.get(d['item'],{}).get('q',d['item'])}**\n" + bq(d.get('text','')) for d in C("q") if d.get("text")])
sec("그림", [f"- {figs.get(d['item'],{}).get('num',d['item'])} {figs.get(d['item'],{}).get('title','')} — {lab.get(d.get('choice'),d.get('choice'))}" + ("\n" + bq(d['text']) if d.get("text") else "") for d in C("fig")])
sec("편집자 메모에 대한 의견", [f"- {notes.get(d['item'],{}).get('name',d['item'])}: {d.get('text','')}" for d in C("note") if d.get("choice") == "fix"])
sec("편집자 메모 확인", [f"- 확인 {cnt('note','ok')}건"] if cnt("note", "ok") else [])
if C("intake"):
    d = C("intake")[0]
    sec("책 기본 정보", [f"- 확인: {'예' if d.get('choice')=='ok' else '아니오'}"] + [f"- {k}: {v}" for k, v in (d.get("fields") or {}).items()])
sec("원고에 반영한 문장", [f"- {a[0]} ({a[1]}) L{a[2]}: {a[3]} → {a[4]}" for a in log["applied"]])
sec("반영하지 못한 것 (편집자 확인)", [f"- {s[0]} ({s[1]}): {s[2]}" for s in log["skipped"]])
os.makedirs(P("report"), exist_ok=True)
open(P("report", f"author-reply-{rid}.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
os.makedirs(P("portal", "rounds", rid), exist_ok=True)
json.dump(D, open(P("portal", "rounds", rid, "decisions.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------- 커밋 ----------
if "--commit" in sys.argv and os.path.isdir(P(".git")):
    g = lambda *a: subprocess.run(["git", "-C", mdir, *a], capture_output=True, text=True)
    g("add", "manuscript.md", f"report/author-reply-{rid}.md", f"portal/rounds/{rid}/decisions.json")
    msg = f"user-edit: 저자 {rid} 검토 반영 (문장 {sum(1 for a in log['applied'] if a[1] in ('rej','edit'))} · 문단 {sum(1 for a in log['applied'] if a[1]=='para')})"
    print(g("-c", "user.name=StoryWeave", "-c", "user.email=james@kstory.org", "commit", "-m", msg).stdout.strip())
print(json.dumps({"round": rid, "decisions": len(D), "applied": len(log["applied"]), "skipped": len(log["skipped"]),
                  "report": f"report/author-reply-{rid}.md"}, ensure_ascii=False))
