#!/usr/bin/env python3
"""sw-learn: 시스템 수정본(B)과 사용자 최종본(C)을 비교해 판정을 추론하고 규칙 점수를 갱신한다.

사용: python3 learn.py <manuscript_dir> --system <git-ref> [--user <git-ref>] [--stages language,humanizer]
  --system  시스템 마지막 단계 커밋 (예: HEAD~1 또는 커밋 해시)
  --user    사용자 검토 커밋 (기본: 현재 작업 파일 manuscript.md)
  원본(A)은 각 finding 의 before, 시스템(B)은 after 로 대신한다.

판정:
  accepted  C에 after 가 그대로 있음
  rejected  C에 before 가 다시 있음 (되돌림)
  modified  둘 다 없음 → 사용자가 고쳐 씀. 해당 위치의 사용자 문장을 user_text 로 기록(좋은 예시)
  missed    시스템이 건드리지 않은 줄을 사용자가 고침 → 신규 규칙 후보
출력: decisions.jsonl, report/learn.md, evals/rule-scores.json(누적)
"""
import sys, os, json, re, subprocess, difflib, datetime
from collections import defaultdict, Counter

mdir = sys.argv[1]
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
sys_ref, user_ref = arg("--system"), arg("--user")
stages = arg("--stages", "language,humanizer").split(",")
git = lambda *a: subprocess.run(["git", "-C", mdir, *a], capture_output=True, text=True).stdout
B = git("show", f"{sys_ref}:manuscript.md")
C = git("show", f"{user_ref}:manuscript.md") if user_ref else open(os.path.join(mdir, "manuscript.md"), encoding="utf-8").read()
Bl, Cl = B.split("\n"), C.split("\n")
F = [json.loads(l) for l in open(os.path.join(mdir, "findings.jsonl"), encoding="utf-8")]
F = [f for f in F if f["stage"] in stages and f.get("after") is not None and f["action"] != "comment"]

decisions, touched_B = [], set()
for f in F:
    a, b = f["after"], f["before"]
    ln = f["loc"]["line"] - 1
    touched_B.add(ln)
    if a and a in C:
        st, ut = "accepted", None
    elif b and b in C:
        st, ut = "rejected", None
    else:
        st = "modified"
        # 시스템 줄과 가장 비슷한 사용자 줄을 찾아 해당 부분을 기록
        src = Bl[ln] if 0 <= ln < len(Bl) else a
        cand = difflib.get_close_matches(src, Cl, n=1, cutoff=0.3)
        ut = cand[0][:300] if cand else None
    decisions.append({"finding": f["id"], "stage": f["stage"], "rule": f["rule"], "decision": st,
                      "before": b, "system": a, "user_text": ut})

# 시스템이 건드리지 않은 줄의 사용자 수정 = missed
sm = difflib.SequenceMatcher(None, Bl, Cl, autojunk=False)
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal":
        continue
    for k in range(i1, i2):
        if k not in touched_B and Bl[k].strip():
            new = Cl[j1 + (k - i1)] if j1 + (k - i1) < j2 else ""
            decisions.append({"finding": None, "stage": "user", "rule": None, "decision": "missed",
                              "line": k + 1, "system": Bl[k][:300], "user_text": new[:300]})

with open(os.path.join(mdir, "decisions.jsonl"), "w", encoding="utf-8") as fo:
    for d in decisions:
        fo.write(json.dumps(d, ensure_ascii=False) + "\n")

per = defaultdict(Counter)
for d in decisions:
    for r in (d["rule"] or "").split(","):
        if r:
            per[r][d["decision"]] += 1
tot = Counter(d["decision"] for d in decisions)
R = ["# sw-learn 리포트", "", f"- 시스템 {sys_ref} ↔ 사용자 {user_ref or '작업 파일'}",
     f"- 수락 {tot['accepted']} · 부분 수락 {tot['modified']} · 거절 {tot['rejected']} · 놓침 {tot['missed']}", "",
     "| 규칙 | 수락 | 부분 | 거절 | 수락률 |", "|---|---|---|---|---|"]
for r, c in sorted(per.items()):
    n = c["accepted"] + c["modified"] + c["rejected"]
    R.append(f"| {r} | {c['accepted']} | {c['modified']} | {c['rejected']} | {(c['accepted'] + 0.5 * c['modified']) / max(1, n):.0%} |")
R += ["", "## 조치 기준", "", "- 수락률 50% 미만 규칙: 임계값·예외 조정 후보", "- 부분 수락의 user_text: 규칙 예시(after)로 승격 후보",
      "- 놓침: 같은 유형이 3건 이상이면 신규 규칙 후보"]
open(os.path.join(mdir, "report", "learn.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")

# 누적 점수 (플러그인 evals/)
ev = os.path.join(os.path.dirname(__file__), "..", "evals", "rule-scores.json")
os.makedirs(os.path.dirname(ev), exist_ok=True)
hist = json.load(open(ev, encoding="utf-8")) if os.path.exists(ev) else {"runs": []}
hist["runs"].append({"date": datetime.date.today().isoformat(), "manuscript": os.path.basename(os.path.abspath(mdir)),
                     "totals": dict(tot), "rules": {r: dict(c) for r, c in per.items()}})
json.dump(hist, open(ev, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(dict(tot), ensure_ascii=False))
