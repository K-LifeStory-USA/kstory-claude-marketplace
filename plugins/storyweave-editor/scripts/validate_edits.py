#!/usr/bin/env python3
"""edit list 사전 검증: python3 validate_edits.py <manuscript.md> <edits.json>
before 가 해당 줄(±2)에 정확히 한 번 있는지, 각주 표시 보존, edit 겹침, 변경률을 점검한다."""
import sys, os, json, re, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mdemph
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
d = json.load(open(sys.argv[2], encoding="utf-8"))
FN = re.compile(r"\[\^[^\]]+\]"); bad = 0; spans = {}
for i, e in enumerate(d.get("edits", [])):
    ok = [k for k in (0, -1, 1, -2, 2) if 0 <= e["line"]-1+k < len(lines) and lines[e["line"]-1+k].count(e["before"]) == 1]
    msg = []
    if not ok: msg.append("before 위치 없음/중복")
    if sorted(FN.findall(e["before"])) != sorted(FN.findall(e["after"])): msg.append("각주 표시 변경")
    if e.get("stage") not in ("language", "humanizer"): msg.append("stage 오류")
    if ok:
        ln = e["line"] - 1 + ok[0]; s = lines[ln].index(e["before"]); rng = (s, s + len(e["before"]))
        for (a, b) in spans.get(ln, []):
            if rng[0] < b and a < rng[1]: msg.append("다른 edit와 겹침")
        spans.setdefault(ln, []).append(rng)
    if ok:
        ln_ = lines[e["line"] - 1 + ok[0]]
        if mdemph.is_broken(ln_.replace(e["before"], e["after"], 1)) and not mdemph.is_broken(ln_):
            msg.append("굵게(**) 렌더링이 깨짐 — 닫는 ** 앞이 문장부호면 뒤에 조사를 붙이지 말 것(또는 <b>…</b>)")
    if msg:
        bad += 1; print(f"#{i} L{e['line']}: {', '.join(msg)} :: {e['before'][:50]}")
rng = d.get("range", [1, len(lines)])
seg = "\n".join(lines[rng[0]-1:rng[1]])
chg = sum(max(len(e["before"]), len(e["after"])) for e in d.get("edits", []))
print(json.dumps({"edits": len(d.get("edits", [])), "comments": len(d.get("comments", [])), "problems": bad,
                  "approx_change_rate": round(chg / max(1, len(seg)), 3)}, ensure_ascii=False))
