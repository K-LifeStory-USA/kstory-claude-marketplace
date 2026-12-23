#!/usr/bin/env python3
"""sw-format: 원고의 Markdown이 화면·인쇄에서 의도대로 보이는지 점검한다 (내용은 보지 않는다).

사용: python3 format_probe.py <manuscript_dir> [--fix-safe]

점검
  F01 굵게(**) 짝이 맞지 않거나 엉뚱한 자리에 있어 기호가 그대로 보이는 곳
  F02 기울임(*) 짝이 맞지 않는 곳
  F03 그림: 파일이 없거나, 경로가 원고 기준 상대 경로(_attachments/…)가 아닌 곳
  F04 표: 구분선이 없거나 줄마다 칸 수가 다른 곳
  F05 편집 표시 주석(sw:moved·sw:draft)의 짝이 맞지 않는 곳
  F06 남은 HTML 태그(<b> 외), 깨진 각주 표시([^…] 모양이 어긋난 것)
  F07 제목: # 뒤 공백 없음, 제목 줄 끝의 강조 기호 잔여물

--fix-safe 는 뜻이 하나로 정해지는 것만 고친다: F03의 경로 형식. 나머지는 고칠 안(suggest)만 내고,
실제 수정은 sw-format 스킬이 round/edits.py로 한다(편집 기록에 남아 저자가 "고친 곳"으로 확인).
출력: report/format.json, report/format.md, 화면에 요약(JSON)
"""
import sys, os, re, json, hashlib

mdir = sys.argv[1]
SAFE = "--fix-safe" in sys.argv
P = lambda *a: os.path.join(mdir, *a)
L = open(P("manuscript.md"), encoding="utf-8").read().split("\n")
out, fixed = [], 0

def add(rule, i, why, suggest=None, auto=False):
    before = L[i]
    out.append({"id": "fmt-" + hashlib.sha1((rule + before).encode()).hexdigest()[:8], "rule": rule, "line": i + 1,
                "before": before, "suggest": suggest, "why": why, "auto": auto})

PAIR = re.compile(r"\*\*(?=\S)((?:(?!\*\*).)+?)(?<=\S)\*\*")          # 제대로 닫힌 굵게
IPAIR = re.compile(r"(?<![*\w])\*(?=[^\s*])([^*]+?)(?<=[^\s*])\*(?![*\w])")
IMG = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
OPEN = re.compile(r"^<!--\s*sw:(draft|moved)\s+\S+.*-->\s*$"); CLOSE = re.compile(r"^<!--\s*/sw:(draft|moved)\s*-->\s*$")

region = None
i = 0
while i < len(L):
    s = L[i]
    isdef = bool(re.match(r"^\[\^\w+\]:", s))
    # F05
    m = OPEN.match(s)
    if m:
        if region: add("F05", i, "앞의 편집 표시가 닫히기 전에 새 표시가 열렸습니다.")
        region = m.group(1)
    elif CLOSE.match(s):
        if not region: add("F05", i, "여는 표시 없이 닫는 편집 표시만 있습니다.")
        region = None
    # F04 표
    if s.lstrip().startswith("|"):
        j = i
        while j + 1 < len(L) and L[j + 1].lstrip().startswith("|"): j += 1
        rows = L[i:j + 1]
        n = [len(r.strip().strip("|").split("|")) for r in rows]
        if len(rows) >= 2 and not re.match(r"^\s*\|[\s\-:|]+\|?\s*$", rows[1]): add("F04", i, "표의 둘째 줄에 구분선(|---|)이 없어 표로 보이지 않습니다.")
        elif len(set(n)) > 1: add("F04", i + n.index(next(x for x in n if x != n[0])), f"표의 칸 수가 줄마다 다릅니다 (첫 줄 {n[0]}칸).")
        i = j + 1; continue
    # F03 그림
    for m in IMG.finditer(s):
        src = m.group(2)
        rel = "_attachments/" + src.split("_attachments/", 1)[1] if "_attachments/" in src else src
        if rel != src:
            if SAFE: L[i] = L[i].replace(src, rel); fixed += 1
            else: add("F03", i, "그림 경로가 원고 기준 상대 경로가 아닙니다.", s.replace(src, rel), auto=True)
        if not re.match(r"^[a-z]+://", rel) and not os.path.exists(P(rel)): add("F03", i, f"그림 파일이 없습니다: {rel}")
    if not isdef and not IMG.search(s):
        # F01 굵게
        rest = PAIR.sub(lambda m: m.group(1), s)
        if "**" in rest:
            keep = PAIR.sub(lambda m: "\x01" + m.group(1) + "\x02", s)          # 제대로 된 짝은 남기고 짝 없는 것만 지운 안
            sug = re.sub(r"\*\*[ \t]?", "", keep).replace("\x01", "**").replace("\x02", "**")
            add("F01", i, "굵게 표시(**)의 짝이 맞지 않아 기호가 그대로 보입니다.", sug)
        else:
            # F02 기울임
            r2 = IPAIR.sub(lambda m: m.group(1), rest)
            if re.search(r"(?<![\\*])\*(?!\*)", r2) and not re.match(r"^\s*\*\s", s) and not re.match(r"^(\* \* \*|\*\*\*)\s*$", s):
                add("F02", i, "기울임 표시(*)의 짝이 맞지 않습니다.")
        # F06
        tags = [t for t in re.findall(r"</?([a-zA-Z][\w-]*)[^>]*>", s) if t.lower() not in ("b", "sup", "sub", "br")]
        if tags: add("F06", i, "HTML 태그가 남아 있습니다: " + ", ".join(sorted(set(tags))))
        if re.search(r"\[\^\s|\[\^\w+\s+\]|\[ \^", s): add("F06", i, "각주 표시의 모양이 어긋났습니다.")
        # F07
        if re.match(r"^#{1,6}[^#\s]", s): add("F07", i, "제목 기호(#) 뒤에 공백이 없어 제목으로 보이지 않습니다.", re.sub(r"^(#{1,6})", r"\1 ", s), auto=True)
    i += 1
if region: add("F05", len(L) - 1, "편집 표시가 닫히지 않은 채 원고가 끝났습니다.")

if SAFE and fixed: open(P("manuscript.md"), "w", encoding="utf-8").write("\n".join(L))
os.makedirs(P("report"), exist_ok=True)
json.dump(out, open(P("report", "format.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
NAME = {"F01": "굵게 짝", "F02": "기울임 짝", "F03": "그림", "F04": "표", "F05": "편집 표시", "F06": "태그·각주 표시", "F07": "제목"}
md = ["# 형식 점검 (sw-format)", "", f"- 지적 {len(out)}건" + (f" · 자동 수정 {fixed}건" if fixed else ""), ""]
for f in out:
    md += [f"- [{NAME[f['rule']]}] L{f['line']} {f['why']}", f"  - 지금: {f['before'][:160]}"] + ([f"  - 고칠 안: {f['suggest'][:160]}"] if f["suggest"] else [])
open(P("report", "format.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
by = {}
for f in out: by[f["rule"]] = by.get(f["rule"], 0) + 1
print(json.dumps({"findings": len(out), "by_rule": by, "fixed_safe": fixed}, ensure_ascii=False))
