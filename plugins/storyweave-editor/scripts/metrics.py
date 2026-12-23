#!/usr/bin/env python3
"""문체 품질 지표 Q01–Q04 (리포트 전용).

사용: python3 metrics.py <manuscript.md> [--json]
  Q01 문장 길이 분포(평균·표준편차·변동계수)  — AI 판별력 약함, 리듬 품질용
  Q02 어휘 다양도 MATTR(어절, 창 100)          — 높을수록 동의어 순환 의심
  Q03 인접 문장 내용어 중복률                   — 낮을수록 문장 간 연결 약함
  Q04 종결 분포(~다. 비율, '~것이다', '~고 있다')
"""
import sys, os, json, statistics, re
sys.path.insert(0, os.path.dirname(__file__))
from textutil import body_lines, sentences, stem

STOP = set("그 이 저 것 수 등 및 더 또 그리고 하지만 그러나 위해 대한 통해 있는 있다 한다 하는 했다 된다 되는 이러한 우리".split())


def compute(text):
    sents = []
    for _, ln in body_lines(text):
        sents.extend(sentences(ln))
    L = [len(s) for s in sents]
    toks = [t for s in sents for t in s.split()]
    # MATTR
    w = 100
    if len(toks) > w:
        vals = [len(set(toks[i:i + w])) / w for i in range(0, len(toks) - w, 10)]
        mattr = statistics.mean(vals)
    else:
        mattr = len(set(toks)) / max(1, len(toks))
    # adjacent overlap
    def cw(s):
        return {stem(t) for t in s.split() if len(stem(t)) >= 2 and stem(t) not in STOP}
    ov = []
    for a, b in zip(sents, sents[1:]):
        A, B = cw(a), cw(b)
        if A and B:
            ov.append(len(A & B) / len(A | B))
    ends = sum(1 for s in sents if s.endswith("다."))
    return {
        "sentences": len(sents),
        "Q01_len_mean": round(statistics.mean(L), 1) if L else 0,
        "Q01_len_sd": round(statistics.pstdev(L), 1) if L else 0,
        "Q01_len_cv": round(statistics.pstdev(L) / statistics.mean(L), 3) if L else 0,
        "Q02_mattr": round(mattr, 3),
        "Q03_adjacent_overlap": round(statistics.mean(ov), 3) if ov else 0,
        "Q04_da_ratio": round(ends / max(1, len(sents)), 3),
        "Q04_geosida_per_100": round(sum(s.count("것이다") for s in sents) / max(1, len(sents)) * 100, 2),
        "Q04_goitda_per_100": round(sum(s.count("고 있다") for s in sents) / max(1, len(sents)) * 100, 2),
    }


if __name__ == "__main__":
    m = compute(open(sys.argv[1], encoding="utf-8").read())
    print(json.dumps(m, ensure_ascii=False, indent=None if "--json" in sys.argv else 2))
