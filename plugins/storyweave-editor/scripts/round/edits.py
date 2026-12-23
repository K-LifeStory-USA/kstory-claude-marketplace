#!/usr/bin/env python3
"""sw-round-edit: 저자 결정에 따른 '바로 고칠 것'을 원고에 적용하고 편집 기록을 남긴다.

사용: python3 edits.py <manuscript_dir> <plan.json> [--dry]

plan.json
{
  "round": "r2",
  "edits": [
    {"src": "f1", "op": "replace", "line": 136, "find": "옛 문장", "to": "새 문장", "why": "이유", "count": 1},
    {"src": "q4", "op": "replace_all", "find": "전략적 모호성", "to": "지정학적 모호성", "why": "용어 통일"},
    {"src": "q2", "op": "insert_after", "find": "나아갈 수 있다.", "text": " 덧붙일 문장.", "why": "저자 답변 반영"},
    {"src": "q5", "op": "delete_block", "start": "### 지울 절 제목", "end": "---", "why": "저자: 빼 주세요"}
  ]
}
- line은 찾을 위치의 힌트(1부터). 없으면 원고 전체에서 찾는다. find가 여러 곳이면 line에 가장 가까운 곳.
- 각 항목에 confirm(true: 저자 확인 필요)·ask(저자에게 물을 말)를 넣으면 포털 2차 카드에 그대로 쓰인다.
- 하나라도 찾지 못하면 아무것도 쓰지 않고 멈춘다 (--dry: 점검만).
출력: manuscript.md 수정, report/<round>-edits.json(누적), report/<round>-edits.md
"""
import sys, os, json

mdir, plan_p = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
P = lambda *a: os.path.join(mdir, *a)
plan = json.load(open(plan_p, encoding="utf-8"))
rid = plan.get("round", "r2")
L = open(P("manuscript.md"), encoding="utf-8").read().split("\n")
log, errs = [], []

def where(find, hint):
    hits = [i for i, s in enumerate(L) if find in s]
    if not hits: return None
    return min(hits, key=lambda i: abs(i + 1 - (hint or 1)))

meta = lambda e: {k: e[k] for k in ("confirm", "ask", "stage") if k in e}
for e in plan["edits"]:
    op, src, why = e.get("op", "replace"), e.get("src", "editor"), e.get("why", "")
    if op in ("replace", "insert_after"):
        i = where(e["find"], e.get("line"))
        if i is None: errs.append(f"{src}: 찾지 못함 {e['find'][:50]!r}"); continue
        if op == "replace":
            L[i] = L[i].replace(e["find"], e["to"], e.get("count", 1))
            log.append({"src": src, "line": i + 1, "before": e["find"], "after": e["to"], "why": why, **meta(e)})
        else:
            k = L[i].index(e["find"]) + len(e["find"])
            # 바로 뒤의 각주 표시는 건너뛴다
            while L[i][k:k + 2] == "[^":
                k = L[i].index("]", k) + 1
            L[i] = L[i][:k] + e["text"] + L[i][k:]
            log.append({"src": src, "line": i + 1, "before": "", "after": e["text"].strip(), "why": why, "kind": "insert", **meta(e)})
    elif op == "replace_all":
        n = 0
        for i, s in enumerate(L):
            if e["find"] in s and not s.startswith("[^"):
                L[i] = s.replace(e["find"], e["to"]); n += 1
                log.append({"src": src, "line": i + 1, "before": e["find"], "after": e["to"], "why": why, **meta(e)})
        if not n: errs.append(f"{src}: 찾지 못함 {e['find'][:50]!r}")
    elif op == "delete_block":
        s = where(e["start"], e.get("line"))
        if s is None: errs.append(f"{src}: 시작 줄 없음 {e['start'][:50]!r}"); continue
        end = e.get("end")
        t = s + 1
        if end:
            while t < len(L) and not L[t].startswith(end): t += 1
            t += 1                                   # 끝 표시 줄까지 지운다
        else:
            while t < len(L) and not L[t].startswith("#"): t += 1
        removed = "\n".join(L[s:t]).strip()
        del L[s:t]
        log.append({"src": src, "line": s + 1, "before": removed[:300] + ("…" if len(removed) > 300 else ""), "after": "", "why": why, "kind": "delete", **meta(e)})
    else:
        errs.append(f"{src}: 모르는 op {op}")

if errs:
    print("\n".join(errs)); raise SystemExit("적용하지 않았습니다 (위 항목 확인).")
if DRY:
    print(json.dumps({"ok": len(log)}, ensure_ascii=False)); raise SystemExit(0)

open(P("manuscript.md"), "w", encoding="utf-8").write("\n".join(L))
os.makedirs(P("report"), exist_ok=True)
lp = P("report", f"{rid}-edits.json")
old = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else []
json.dump(old + log, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
LAB = {"fmt": "형식", "f": "사실 확인", "l": "일관성", "q": "저자 답변", "s": "구조", "h": "형식"}
md = [f"# {rid} 편집 ① — 저자 결정에 따른 직접 수정", "", "포털 다음 회차에서 \"1차 답변대로 고친 곳\"으로 보여 드립니다.", ""]
for x in old + log:
    md.append(f"- [{LAB.get('fmt' if x['src'].startswith('fmt') else x['src'][:1], '편집')}] L{x['line']} {x['why']}" + (" ✋" if x.get("confirm") else ""))
    if x["before"]: md.append(f"  - 전: {x['before'][:200]}")
    if x["after"]: md.append(f"  - 후: {x['after'][:200]}")
open(P("report", f"{rid}-edits.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
print(json.dumps({"applied": len(log), "log": lp}, ensure_ascii=False))
