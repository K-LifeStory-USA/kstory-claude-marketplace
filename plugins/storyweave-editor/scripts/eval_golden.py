#!/usr/bin/env python3
"""골든셋 평가: 편집자 표시(labels/editor-marks.jsonl)를 시스템 수정이 얼마나 다뤘는지 측정.

사용: python3 eval_golden.py <manuscript_dir> [--stages language,humanizer]
- 라벨마다 시스템 findings(before 텍스트)와 겹치는지 확인 → 재현율(coverage)
- 못 잡은 라벨 목록 = 신규 규칙 후보
- 정밀도는 측정하지 않는다: 편집자가 표시하지 않은 곳의 수정이 틀렸다는 뜻은 아니기 때문(sw-learn 에서 측정)
출력: report/eval-golden.md, stdout 요약
"""
import sys, os, json, re
from collections import Counter

mdir = sys.argv[1]
stages = sys.argv[sys.argv.index("--stages") + 1].split(",") if "--stages" in sys.argv else ["language", "humanizer"]
labels = [json.loads(l) for l in open(os.path.join(mdir, "labels", "editor-marks.jsonl"), encoding="utf-8")]
F = [json.loads(l) for l in open(os.path.join(mdir, "findings.jsonl"), encoding="utf-8")]
F = [f for f in F if f["stage"] in stages and f.get("before")]

norm = lambda s: re.sub(r"[\s\*\\'‘’\"“”]", "", s or "")


def overlap(lbl, before):
    a, b = norm(lbl), norm(before)
    if not a or not b:
        return 0.0
    if a in b or b in a:
        return 1.0
    # 최장 공통 부분 문자열 비율
    best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            if a[i:j] in b:
                best = j - i
            else:
                break
    return best / min(len(a), len(b))


rows, hit_rules = [], Counter()
for L in labels:
    best, fb = 0.0, None
    ctx = norm(L.get("context", ""))
    for f in F:
        b = norm(f["before"])
        # 같은 위치인지: 수정 전 문자열이 라벨이 있던 줄(문맥)에 있어야 함
        if not (b[:15] in ctx or any(b[i:i + 12] in ctx for i in range(0, max(1, len(b) - 12), 6))):
            continue
        o = overlap(L["text"], f["before"])
        # 라벨 표현이 수정 후에도 그대로 남아 있으면 '다뤘다'고 보지 않음
        if o >= 0.3 and norm(L["text"]) in norm(f["after"]):
            o = min(o, 0.29)
        if o > best:
            best, fb = o, f
    status = "covered" if best >= 0.6 else ("partial" if best >= 0.3 else "missed")
    if fb and status != "missed":
        for r in fb["rule"].split(","):
            hit_rules[r] += 1
    rows.append({**L, "status": status, "overlap": round(best, 2),
                 "rule": fb["rule"] if fb and status != "missed" else None,
                 "after": fb["after"] if fb and status != "missed" else None})

c = Counter(r["status"] for r in rows)
n = len(rows)
R = ["# 골든셋 평가 (편집자 표시 대비)", "",
     f"- 라벨 {n}건 · 포함 {c['covered']} · 부분 {c['partial']} · 놓침 {c['missed']}",
     f"- 재현율: 엄격 {c['covered']/n:.0%} · 부분 포함 {(c['covered']+c['partial'])/n:.0%}",
     "- 정밀도는 여기서 측정하지 않음 → sw-learn(사용자 Diff 검토 후)", "",
     "## 라벨을 잡은 규칙", "", "| 규칙 | 건수 |", "|---|---|"] + [f"| {k} | {v} |" for k, v in hit_rules.most_common()]
R += ["", "## 놓친 라벨 (신규 규칙 후보)", ""]
R += [f"- 원본 L{r['line']}: `{r['text'][:70]}`" for r in rows if r["status"] == "missed"]
R += ["", "## 잡은 라벨 예시", ""]
R += [f"- [{r['rule']}] `{r['text'][:50]}` → `{(r['after'] or '')[:60]}`" for r in rows if r["status"] == "covered"][:15]
os.makedirs(os.path.join(mdir, "report"), exist_ok=True)
open(os.path.join(mdir, "report", "eval-golden.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
json.dump(rows, open(os.path.join(mdir, "report", "eval-golden.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"labels": n, **c}, ensure_ascii=False))
