#!/usr/bin/env python3
"""H08 번호 순서·연속성 검사 (장, 표, 그림, 각주, 첨부 파일).

사용: python3 numbering.py <manuscript_dir> [--fix]
검사
  장     : '제N장'이 1부터 빠짐없이 순서대로인지, PART·부록 번호 연속성
  표·그림: 장별로 1부터 빠짐없이·중복 없이·순서대로인지, 장 번호 접두가 현재 장과 같은지,
           참조만 있고 정의가 없는 번호, 정의만 있고 본문 참조가 없는 번호
  각주   : 본문 등장 순서가 1,2,3… 연속인지, 정의 누락·중복, 정의가 번호 순으로 놓였는지
  첨부   : 본문 이미지 경로의 파일 존재, 파일명 규칙 fig|tbl-<장>-<번호>, 캡션 번호와 파일명 번호 일치,
           본문에서 쓰지 않는 첨부(fig-0-* 리포트용은 제외)
--fix  : 안전한 것만 자동 수정 — 각주 정의를 번호 순으로 모아 문서 끝에 정렬
출력: findings.jsonl (stage=numbering 교체), report/numbering.md
"""
import sys, os, re, json
from collections import OrderedDict, defaultdict

mdir = sys.argv[1]
FIX = "--fix" in sys.argv
mp = os.path.join(mdir, "manuscript.md")
text = open(mp, encoding="utf-8").read()
L = text.split("\n")
F = []


def add(rule, sev, action, line, before, reason, after=None):
    F.append(OrderedDict(id=f"n-{len(F)+1:04d}", stage="numbering", rule=rule, school=[], severity=sev,
                         action=action, loc={"line": line}, before=before, after=after, reason=reason))


ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}
LABEL = re.compile(r"\\?[\[\(](표|그림)\s*(\d+)\s*-\s*(\d+)\\?[\]\)]|(?<![\w\[\(])(표|그림)\s+(\d+)\s*-\s*(\d+)")

# ---------- 1. 장·PART·부록 ----------
chap_of, cur = {}, None
chaps, parts, apps = [], [], []
for i, ln in enumerate(L, 1):
    m = re.match(r"^#{1,3}\s+.*?제\s*(\d+)\s*장", ln)
    if m and not ln.startswith("####"):
        cur = int(m.group(1)); chaps.append((cur, i))
    m = re.match(r"^#\s+PART\s+([IVX]+)", ln)
    if m:
        parts.append((ROMAN.get(m.group(1), 0), i))
    m = re.match(r"^#\s+\[부록\s*(\d+)\]", ln)
    if m:
        cur = f"부록{m.group(1)}"; apps.append((int(m.group(1)), i))
    if re.match(r"^#\s+(참고문헌|핵심 키워드|에필로그)", ln):
        cur = None if not ln.startswith("# 에필로그") else "에필로그"
    chap_of[i] = cur


def seq_check(items, what, rule="H08", sep=" ", suf=""):
    """items: [(번호, 줄)] 문서 순서. 1부터 시작·누락·중복·역순을 검사 (역순은 계열당 1건으로 묶음)."""
    expect, seen, back = 1, set(), []
    for n, ln in items:
        label = f"{what}{sep}{n}{suf}"
        if n in seen:
            add(rule, "S1", "report", ln, label, f"{label} 번호 중복")
        elif n < expect:
            back.append((n, ln))
        elif n > expect:
            miss = ", ".join(f"{what}{sep}{k}{suf}" for k in range(expect, n))
            why = f"{miss} 없음 — {what}{sep}{n}부터 시작" if expect == 1 else f"{miss} 누락 ({what}{sep}{expect - 1}{suf} 다음에 {label})"
            add(rule, "S1", "report", ln, label, why)
        seen.add(n)
        expect = max(expect, n + 1)
    if back:
        add(rule, "S1", "report", back[0][1], ", ".join(f"{what}{sep}{n}{suf}" for n, _ in back),
            f"번호가 앞 번호보다 뒤에 나옴 {len(back)}건 (문서 순서와 번호 순서가 다름)")


seq_check(chaps, "제", sep="", suf="장")
seq_check(parts, "PART")
seq_check(apps, "부록")

# ---------- 2. 표·그림 ----------
defs = defaultdict(list)   # kind -> [(ch, n, line)]
refs = defaultdict(list)   # (kind, ch, n) -> [line]
fn_start = next((i for i, l in enumerate(L, 1) if l.startswith("[^")), len(L) + 1)
for i, ln in enumerate(L, 1):
    if ln.startswith("[^"):
        # 각주 안 언급은 참조로만 센다
        for m in LABEL.finditer(ln):
            g = [x for x in m.groups() if x]
            refs[(g[0], int(g[1]), int(g[2]))].append(i)
        continue
    s = ln.strip().strip("*").strip()
    img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", s)
    starts = re.match(r"^(#{1,6}\s*)?\\?[\[\(]?(표|그림)\s*\d+\s*-\s*\d+", s) is not None
    # 캡션: 헤딩이거나, 굵게 표시된 줄이거나, 짧은 줄(라벨 + 제목) — 문장 속 '(표 5-2)에서…'는 참조
    is_caption = img is not None or (starts and (ln.lstrip().startswith(("#", "**", "*")) or len(s) <= 60))
    for m in LABEL.finditer(img.group(1) if img else ln):
        g = [x for x in m.groups() if x]
        kind, a, b = g[0], int(g[1]), int(g[2])
        if is_caption:
            if not any(d[0] == a and d[1] == b for d in defs[kind]):
                defs[kind].append((a, b, i))
        else:
            refs[(kind, a, b)].append(i)
        if is_caption:
            break

for kind, items in defs.items():
    by_ch = defaultdict(list)
    for a, b, ln in items:
        by_ch[a].append((b, ln))
        ch = chap_of.get(ln)
        if isinstance(ch, int) and a != ch:
            add("H08", "S2", "report", ln, f"{kind} {a}-{b}", f"{kind} {a}-{b}: 제{ch}장 안에 있는데 번호는 {a}장 (장 번호 접두 불일치)")
    for a, lst in by_ch.items():
        seq_check(lst, f"{kind} {a}-", sep="")
    # 장 순서
    order = [a for a, b, ln in sorted(items, key=lambda x: x[2])]
    for x, y in zip(order, order[1:]):
        if y < x:
            ln = next(l for a, b, l in items if a == y)
            add("H08", "S2", "report", ln, f"{kind} {y}-", f"{kind}의 장 번호가 문서 순서와 다름 ({kind} {x}-… 다음에 {kind} {y}-…)")
defined = {(k, a, b) for k, its in defs.items() for a, b, _ in its}
for key, lines in refs.items():
    if key not in defined:
        add("H08", "S1", "report", lines[0], f"{key[0]} {key[1]}-{key[2]}", f"{key[0]} {key[1]}-{key[2]}: 참조는 {len(lines)}곳 있지만 원고에 해당 {key[0]}이(가) 없음")
unref = [(k, a, b) for k, a, b in sorted(defined) if (k, a, b) not in refs]
if unref:
    ln = min(l for k, a, b in unref for x, y, l in defs[k] if (x, y) == (a, b))
    add("H08", "S3", "comment", ln, ", ".join(f"{k} {a}-{b}" for k, a, b in unref),
        f"본문에서 한 번도 언급하지 않는 표·그림 {len(unref)}개 — 본문에 '(그림 5-1 참조)'처럼 연결 권장")

# ---------- 3. 각주 ----------
FN_REF = re.compile(r"\[\^([^\]\s]+)\](?!:)")
FN_DEF = re.compile(r"^\[\^([^\]\s]+)\]:")
order, def_pos = [], OrderedDict()
for i, ln in enumerate(L, 1):
    dm = FN_DEF.match(ln)
    if dm:
        if dm.group(1) in def_pos:
            add("H08", "S1", "report", i, f"[^{dm.group(1)}]", "같은 번호의 각주 정의가 두 번 있음")
        def_pos[dm.group(1)] = i
        continue
    for m in FN_REF.finditer(ln):
        if m.group(1) not in order:
            order.append(m.group(1))
nums = [int(x) for x in order if x.isdigit()]
if nums != list(range(1, len(nums) + 1)):
    bad = next((k for k, (x, y) in enumerate(zip(nums, range(1, len(nums) + 1))) if x != y), None)
    add("H08", "S1", "report", None, f"본문 각주 순서 {nums[:12]}…", f"본문에 처음 나오는 순서가 1부터 연속이 아님 ({bad + 1}번째 각주가 {nums[bad]})" if bad is not None else "각주 번호 연속 아님")
for x in order:
    if x not in def_pos:
        add("H08", "S1", "report", None, f"[^{x}]", "본문에서 쓰지만 정의가 없음")
def_nums = [int(k) for k in def_pos if k.isdigit()]
if def_nums != sorted(def_nums):
    add("H08", "S2", "autofix" if FIX else "report", def_pos[next(iter(def_pos))], f"정의 순서 {def_nums[:10]}…",
        "각주 정의가 번호 순으로 놓여 있지 않음" + (" → 번호 순으로 정렬해 문서 끝에 모음" if FIX else " (--fix 로 정렬 가능)"))
    if FIX:
        blocks, keep, i = {}, [], 0
        while i < len(L):
            dm = FN_DEF.match(L[i])
            if dm:
                j = i + 1
                while j < len(L) and L[j].strip() and not FN_DEF.match(L[j]) and not L[j].startswith("#") and (L[j].startswith((" ", "\t")) or not L[j].startswith(("\\[", "!["))):
                    j += 1
                blocks[dm.group(1)] = L[i:j]
                i = j
                continue
            keep.append(L[i]); i += 1
        while keep and not keep[-1].strip():
            keep.pop()
        out = keep + ["", "---", ""]
        for k in sorted(blocks, key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else 0, x)):
            out += blocks[k] + [""]
        L = out
        open(mp, "w", encoding="utf-8").write("\n".join(L).rstrip() + "\n")

# ---------- 4. 첨부 ----------
att = os.path.join(mdir, "_attachments")
used = set()
for i, ln in enumerate(L, 1):
    for m in re.finditer(r"!\[([^\]]*)\]\(([^)]+)\)", ln):
        alt, path = m.group(1), m.group(2)
        fn = os.path.basename(path)
        used.add(fn)
        if not os.path.exists(os.path.join(mdir, path)):
            add("H08", "S1", "report", i, path, "본문이 참조하는 이미지 파일이 없음")
        fm = re.match(r"^(fig|tbl)-(\d+)-(\d+)\.", fn)
        if not fm:
            add("H08", "S2", "report", i, fn, "파일명이 규칙(fig|tbl-<장>-<번호>)과 다름")
            continue
        lm = LABEL.search(alt)
        if lm:
            g = [x for x in lm.groups() if x]
            if (int(g[1]), int(g[2])) != (int(fm.group(2)), int(fm.group(3))):
                add("H08", "S1", "report", i, f"{alt} ↔ {fn}", "캡션 번호와 파일명 번호가 다름")
if os.path.isdir(att):
    for fn in sorted(os.listdir(att)):
        stem = os.path.splitext(fn)[0]
        if fn.endswith((".svg", ".png")) and not fn.startswith("fig-0-") and fn not in used and \
                not any(os.path.splitext(u)[0] == stem for u in used):
            add("H08", "S3", "comment", None, fn, "_attachments 에 있지만 본문에서 쓰지 않는 이미지")

# ---------- 출력 ----------
fp = os.path.join(mdir, "findings.jsonl")
keep_f = [l for l in open(fp, encoding="utf-8") if l.strip() and json.loads(l).get("stage") != "numbering"] if os.path.exists(fp) else []
with open(fp, "w", encoding="utf-8") as f:
    f.writelines(keep_f)
    for x in F:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")
R = ["# 번호 순서·연속성 리포트 (H08)", "",
     f"- 장 {len(chaps)}개 · PART {len(parts)}개 · 부록 {len(apps)}개 · 표 정의 {len(defs.get('표', []))}개 · 그림 정의 {len(defs.get('그림', []))}개 · 각주 {len(order)}개",
     f"- 지적 {len(F)}건", "", "| 위치 | 대상 | 내용 |", "|---|---|---|"]
R += [f"| {('L' + str(x['loc']['line'])) if x['loc']['line'] else '-'} | `{(x['before'] or '')[:40]}` | {x['reason']} |" for x in F]
os.makedirs(os.path.join(mdir, "report"), exist_ok=True)
open(os.path.join(mdir, "report", "numbering.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print(json.dumps({"findings": len(F), "fixed": FIX}, ensure_ascii=False))
