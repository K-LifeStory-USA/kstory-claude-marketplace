#!/usr/bin/env python3
"""규칙 기반 1차 탐지 (rules/common.json 의 detect.regex 사용).

사용: python3 detect.py <manuscript_dir> --stage language|humanizer [--rules <common.json>]
출력: <manuscript_dir>/report/detect-<stage>.jsonl  (LLM 단계의 입력 힌트)
      stdout 에 규칙별 건수
findings.jsonl 에는 쓰지 않는다. 실제 수정이 확정될 때 apply_edits.py 가 기록한다.
"""
import sys, os, re, json
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(__file__))
from textutil import body_lines, sentences, clean


def main():
    mdir = sys.argv[1]
    stage = sys.argv[sys.argv.index("--stage") + 1]
    rp = sys.argv[sys.argv.index("--rules") + 1] if "--rules" in sys.argv else \
        os.path.join(os.path.dirname(__file__), "..", "profiles", "rules", "common.json")
    rules = [r for r in json.load(open(rp, encoding="utf-8"))["rules"]
             if r["stage"] == stage and r["detect"].get("regex")]
    text = open(os.path.join(mdir, "manuscript.md"), encoding="utf-8").read()
    lines = body_lines(text)
    hits = []
    total = Counter()
    for r in rules:
        rx = re.compile(r["detect"]["regex"])
        scope = r["detect"].get("scope", "sentence")
        thr = r["detect"].get("threshold")
        if scope == "paragraph":
            for n, ln in lines:
                c = len(rx.findall(clean(ln)))
                if thr and c >= thr:
                    hits.append({"rule": r["id"], "line": n, "count": c, "text": clean(ln)[:160]})
                    total[r["id"]] += 1
        else:
            for n, ln in lines:
                for s in sentences(ln):
                    for m in rx.finditer(s):
                        hits.append({"rule": r["id"], "line": n, "match": m.group(0).strip(), "sentence": s[:200]})
                        total[r["id"]] += 1
            if scope == "text" and thr and total[r["id"]] < thr:
                # 전체 빈도가 임계값 미만이면 신호 아님
                hits = [h for h in hits if h["rule"] != r["id"]]
                total[r["id"]] = 0
    # S07 긴 문장, A13 쉼표 과다, R02 근접 반복 (정규식 외 규칙)
    extra = Counter()
    for n, ln in lines:
        ss = sentences(ln)
        for s in ss:
            if stage == "language" and len(s) >= 120 and s.count(",") >= 3:
                hits.append({"rule": "S07", "line": n, "len": len(s), "sentence": s[:200]}); extra["S07"] += 1
            if stage == "humanizer" and s.count(",") >= 3:
                hits.append({"rule": "A13", "line": n, "commas": s.count(","), "sentence": s[:200]}); extra["A13"] += 1
        if stage == "language":
            # 같은 2어절 표현이 인접 3문장 안에서 반복
            for i in range(len(ss)):
                grams = set(zip(ss[i].split(), ss[i].split()[1:]))
                for j in range(i + 1, min(i + 3, len(ss))):
                    g2 = set(zip(ss[j].split(), ss[j].split()[1:]))
                    rep = [" ".join(g) for g in grams & g2 if all(len(x) >= 2 for x in g)]
                    for r_ in rep:
                        hits.append({"rule": "R02", "line": n, "match": r_, "sentence": ss[j][:200]}); extra["R02"] += 1
    total.update(extra)
    os.makedirs(os.path.join(mdir, "report"), exist_ok=True)
    with open(os.path.join(mdir, "report", f"detect-{stage}.jsonl"), "w", encoding="utf-8") as f:
        for h in hits:
            f.write(json.dumps(h, ensure_ascii=False) + "\n")
    print(json.dumps(dict(sorted(total.items())), ensure_ascii=False))


if __name__ == "__main__":
    main()
