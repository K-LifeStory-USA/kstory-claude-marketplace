#!/usr/bin/env python3
"""LLM이 만든 수정 목록(edit list)을 원고에 적용하고 findings 를 기록한다.

사용: python3 apply_edits.py <manuscript_dir> --stage language|humanizer <edits.json> [<edits.json> ...]

edits.json 형식:
  {"edits": [{"line": 12, "before": "원문 부분 문자열", "after": "수정문", "stage": "language",
              "rules": ["S02"], "reason": "번역투"}],
   "comments": [{"line": 40, "rules": ["C01"], "note": "문단 요지가 뒤에 있음"}]}

- 지정한 stage 의 edit 만 적용한다(같은 파일을 두 단계에 나눠 쓸 수 있다).
- before 는 해당 줄(±2줄 허용)에 정확히 한 번 있어야 적용한다. 아니면 건너뛰고 리포트에 남긴다.
- 각주 표시([^n])나 보호 표현(voice.json)이 사라지는 edit 은 거부한다.
- findings.jsonl 의 해당 stage 항목을 교체하고, 변경률을 계산해 report/<stage>.md 에 쓴다.
"""
import sys, os, json, re, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mdemph
from collections import Counter, OrderedDict

mdir = sys.argv[1]
stage = sys.argv[sys.argv.index("--stage") + 1]
files = [a for a in sys.argv[2:] if a.endswith(".json")]
mp = os.path.join(mdir, "manuscript.md")
lines = open(mp, encoding="utf-8").read().split("\n")
orig = list(lines)
voice = json.load(open(os.path.join(mdir, "voice.json"), encoding="utf-8")) if os.path.exists(os.path.join(mdir, "voice.json")) else {}
protected = voice.get("protected_phrases", [])
FN = re.compile(r"\[\^[^\]]+\]")
NUM = re.compile(r"\d[\d,.]*")

edits, comments = [], []
for f in files:
    d = json.load(open(f, encoding="utf-8"))
    edits += [e for e in d.get("edits", []) if e.get("stage") == stage]
    if stage == "language":   # 코멘트는 language 단계 리포트에 한 번만
        comments += d.get("comments", [])

applied, skipped = [], []
for e in sorted(edits, key=lambda x: x["line"]):
    b, a = e["before"], e["after"]
    reason = None
    if b == a or not b:
        reason = "변경 없음"
    elif sorted(FN.findall(b)) != sorted(FN.findall(a)):
        reason = "각주 표시 변경"
    elif any(p in b and p not in a for p in protected):
        reason = "보호 표현 변경"
    elif sorted(NUM.findall(b)) != sorted(NUM.findall(a)) and not set(e.get("rules", [])) & {"N01", "N03", "N04"}:
        reason = "숫자 변경(사실 수정은 저자 확인 필요)"
    hit = None
    if not reason:
        for off in (0, -1, 1, -2, 2):
            k = e["line"] - 1 + off
            if 0 <= k < len(lines) and lines[k].count(b) == 1:
                hit = k; break
        if hit is None:
            reason = "원문 위치를 찾지 못함(이미 바뀌었거나 중복)"
    if not reason and hit is not None:
        after_line = lines[hit].replace(b, a, 1)
        if mdemph.is_broken(after_line) and not mdemph.is_broken(lines[hit]):
            reason = "굵게(**) 렌더링이 깨짐 — '**…)**다'처럼 문장부호 뒤 닫는 **에 글자가 붙으면 닫히지 않음"
    if reason:
        skipped.append({**e, "skip": reason}); continue
    lines[hit] = lines[hit].replace(b, a, 1)
    applied.append({**e, "line": hit + 1})

# 변경률: 수정 대상 범위(본문) 대비 바뀐 글자 비율
def body_text(ls):
    out = []
    for l in ls:
        if l.startswith("# 참고문헌"):
            break
        out.append(l)
    return "\n".join(out)
A, B = body_text(orig), body_text(lines)
changed = 0
for x, y in zip(orig, lines):          # 줄 단위로만 비교 (전체 SequenceMatcher는 느림)
    if x != y:
        sm = difflib.SequenceMatcher(None, x, y, autojunk=False)
        changed += sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal")
rate = changed / max(1, len(A))

open(mp, "w", encoding="utf-8").write("\n".join(lines))

prefix = {"language": "g", "humanizer": "u"}.get(stage, stage[0])
F = []
for e in applied:
    F.append(OrderedDict(id=f"{prefix}-{len(F)+1:04d}", stage=stage, rule=",".join(e.get("rules", [])), school=e.get("schools", []),
                         severity=e.get("severity", "S2"), action="suggest", loc={"line": e["line"]},
                         before=e["before"], after=e["after"], reason=e.get("reason", "")))
for c in comments:
    F.append(OrderedDict(id=f"{prefix}-{len(F)+1:04d}", stage=stage, rule=",".join(c.get("rules", [])), school=[],
                         severity="S3", action="comment", loc={"line": c["line"]}, before=None, after=None, reason=c.get("note", "")))
fp = os.path.join(mdir, "findings.jsonl")
keep = [l for l in open(fp, encoding="utf-8") if l.strip() and json.loads(l).get("stage") != stage] if os.path.exists(fp) else []
with open(fp, "w", encoding="utf-8") as f:
    f.writelines(keep)
    for x in F:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")

rc = Counter(r for e in applied for r in e.get("rules", []))
sc = Counter(e["skip"] for e in skipped)
guard = "정상" if rate < 0.30 else ("경고: 의미 보존 재확인" if rate < 0.50 else "중단 권고: 사람 검토")
R = [f"# sw-{stage} 리포트", "",
     f"- 적용 {len(applied)}건 · 건너뜀 {len(skipped)}건 · 코멘트 {len(comments)}건",
     f"- 변경률 {rate:.1%} (본문 기준) → {guard}", "",
     "## 규칙별 적용", "", "| 규칙 | 건수 |", "|---|---|"] + [f"| {k} | {v} |" for k, v in rc.most_common()]
if skipped:
    R += ["", "## 건너뛴 수정", "", "| 이유 | 건수 |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sc.items()]
    R += [""] + [f"- L{e['line']} [{','.join(e.get('rules', []))}] {e['skip']}: `{e['before'][:60]}`" for e in skipped[:40]]
if comments:
    R += ["", "## 코멘트 (수정 대신 저자·편집자 판단)", ""]
    R += [f"- L{c['line']} [{','.join(c.get('rules', []))}] {c.get('note', '')}" for c in sorted(comments, key=lambda c: c['line'])]
os.makedirs(os.path.join(mdir, "report"), exist_ok=True)
open(os.path.join(mdir, "report", f"{stage}.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print(json.dumps({"stage": stage, "applied": len(applied), "skipped": len(skipped), "comments": len(comments),
                  "change_rate": round(rate, 4), "skip_reasons": dict(sc)}, ensure_ascii=False))
