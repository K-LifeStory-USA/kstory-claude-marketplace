#!/usr/bin/env python3
"""sw-hygiene: 구조·위생 검사 및 자동 수정 (규칙 H01–H07).

사용:
  python3 hygiene.py <manuscript_dir> [--fix] [--labels]

  <manuscript_dir>/manuscript.md 를 읽는다.
  --labels  편집자 표시(빨간 글씨·하이라이트)를 labels/editor-marks.jsonl 로 먼저 추출
  --fix     자동 수정을 manuscript.md 에 적용 (없으면 점검만)
출력:
  findings.jsonl (stage=hygiene 항목을 교체), report/hygiene.md
"""
import json, re, sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mdemph
from collections import Counter, OrderedDict

STAGE = "hygiene"

# ---------- helpers ----------
TAG_RE = re.compile(r"</?(font|mark|span|u|b|i)\b[^>]*>", re.I)
RED_RE = re.compile(r'<font color="#ff0000">(.*?)</font>', re.S | re.I)
MARK_RE = re.compile(r"<mark[^>]*>(.*?)</mark>", re.S | re.I)
HEAD_RE = re.compile(r"^(#{1,6})(\s*)(.*)$")
FN_REF_RE = re.compile(r"\[\^([^\]\s]+)\](?!:)")
FN_DEF_RE = re.compile(r"^\[\^([^\]\s]+)\]:\s*(.*)$")
CHAP_RE = re.compile(r"제\s*(\d+)\s*장")
APPX_RE = re.compile(r"\[?부록\s*(\d+)\]?")
FIGTBL_RE = re.compile(r"\\?\[(표|그림)\s*(\d+)-(\d+)\\?\]|\((표|그림)\s*(\d+)-(\d+)\)|(?<![\[\(])(표|그림)\s+(\d+)-(\d+)")


def strip_tags(s):
    return TAG_RE.sub("", s)


def norm_title(s):
    s = strip_tags(s)
    s = re.sub(r"[\s\*\-—–:·'‘’\"“”,.()\[\]\\]", "", s)
    return s


class Findings:
    def __init__(self):
        self.items = []

    def add(self, rule, severity, action, line, before, after, reason, chapter=None):
        self.items.append(OrderedDict(
            id=f"h-{len(self.items)+1:04d}", stage=STAGE, rule=rule, school=[],
            severity=severity, action=action,
            loc={"line": line, "chapter": chapter},
            before=before[:300] if before else before,
            after=after[:300] if after else after,
            reason=reason))


# ---------- label extraction ----------
def extract_labels(text, out_path):
    labels = []
    lines = text.split("\n")
    for i, ln in enumerate(lines, 1):
        for m in RED_RE.finditer(ln):
            inner = strip_tags(m.group(1)).strip()
            if inner:
                labels.append({"line": i, "kind": "red", "text": inner,
                               "context": strip_tags(ln).strip()[:400]})
        for m in MARK_RE.finditer(ln):
            inner = strip_tags(m.group(1)).strip()
            if inner:
                labels.append({"line": i, "kind": "highlight", "text": inner,
                               "context": strip_tags(ln).strip()[:400]})
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for j, l in enumerate(labels, 1):
            l = {"id": f"lbl-{j:03d}", **l}
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
    return len(labels)


# ---------- checks ----------
def run(text, F):
    lines = text.split("\n")
    in_code = False
    chapter = None
    headings = []          # (line, level, title, chapter)
    toc = []               # (line, chapnum, title)
    in_toc = False
    fig_defs, fig_refs = {}, []  # key -> line
    prev_level = 0

    # pass 1: line-level fixes and heading collection
    for i, raw in enumerate(lines):
        n = i + 1
        ln = raw
        if ln.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue

        # H05 markup residue
        if TAG_RE.search(ln):
            fixed = TAG_RE.sub("", ln)
            F.add("H05", "S1", "autofix", n, ln, fixed, "HTML 태그 잔여물 제거 (텍스트 유지)", chapter)
            ln = fixed
        if "[[" in ln:
            fixed = re.sub(r"\[\^\[\[(\w+)\]\]\]", r"[^\1]", ln)        # [^[[26]]] -> [^26]
            fixed = re.sub(r"\[\[([^\]\|]*?)\]\]", r"\1", fixed)          # [[x]] -> x
            if fixed != ln:
                F.add("H05", "S1", "autofix", n, ln, fixed, "Obsidian 위키링크 잔여물 제거", chapter)
                ln = fixed

        # leading whitespace that breaks markdown
        m = re.match(r"^[ \t]+(#{1,6}\s)", ln)
        if m:
            fixed = ln.lstrip()
            F.add("H02", "S1", "autofix", n, ln, fixed, "헤딩 앞 공백 때문에 헤딩으로 인식되지 않음", chapter)
            ln = fixed
        elif ln.startswith("\t") and ln.strip() and not re.match(r"^\t*([-*+]|\d+\.)\s", ln):
            fixed = ln.lstrip("\t")
            F.add("H02", "S2", "autofix", n, ln[:80], fixed[:80], "문단 앞 탭 때문에 코드 블록으로 렌더링됨", chapter)
            ln = fixed

        # headings
        hm = HEAD_RE.match(ln)
        if hm and not FN_DEF_RE.match(ln):
            hashes, sp, title = hm.groups()
            if sp == "" and title:
                fixed = f"{hashes} {title}"
                F.add("H02", "S1", "autofix", n, ln, fixed, "# 뒤 공백 누락", chapter)
                ln, title = fixed, title
            level = len(hashes)
            if re.search(r"\s#{1,6}\s", title):
                F.add("H02", "S1", "report", n, ln, None,
                      "헤딩 안에 다른 헤딩 기호가 섞여 있음 (두 헤딩이 합쳐진 것으로 보임)", chapter)
            cm = CHAP_RE.search(title)
            am = APPX_RE.search(title)
            if level <= 2 and cm:
                chapter = int(cm.group(1))
            elif level == 1 and am:
                chapter = f"부록{am.group(1)}"
            if prev_level and level > prev_level + 1:
                F.add("H02", "S2", "report", n, ln, None,
                      f"헤딩 단계 건너뜀 (H{prev_level} → H{level})", chapter)
            prev_level = level
            headings.append((n, level, strip_tags(title).strip(), chapter))
            in_toc = norm_title(title) in ("차례", "목차")
            # figure/table defined as heading
            for fm in FIGTBL_RE.finditer(title):
                kind, a, b = [x for x in fm.groups() if x][:3]
                fig_defs.setdefault(f"{kind} {a}-{b}", n)
        elif in_toc and ln.lstrip().startswith("-"):
            cm = CHAP_RE.search(ln)
            if cm:
                t = re.sub(r"^\s*-\s*", "", strip_tags(ln))
                toc.append((n, int(cm.group(1)), t.strip()))

        # 굵게(**) 렌더링 검사: CommonMark 규칙상 닫히지 않는 짝은 <b>…</b>로, 판단이 필요한 것은 리포트
        if "**" in ln and not ln.lstrip().startswith("|"):
            fixed, notes = mdemph.fix(ln)
            if fixed != ln:
                F.add("H02", "S1", "autofix", n, ln[:160], fixed[:160], "굵게 렌더링 수정: " + ", ".join(notes), chapter)
                ln = fixed
            elif notes:
                F.add("H02", "S1", "report", n, ln[:160], None, "굵게 렌더링 문제: " + ", ".join(notes), chapter)

        # figure / table references
        if not hm:
            stripped = ln.strip().strip("*").strip()
            for fm in FIGTBL_RE.finditer(ln):
                kind, a, b = [x for x in fm.groups() if x][:3]
                key = f"{kind} {a}-{b}"
                # caption line: line is (mostly) the label itself or bold caption
                if re.match(r"^\\?[\[\(]?(표|그림)\s*\d+-\d+\\?[\]\)]", stripped) and not FN_DEF_RE.match(ln):
                    fig_defs.setdefault(key, n)
                    if kind == "그림" and len(norm_title(stripped)) <= 8:
                        # placeholder: look ahead for an image
                        nxt = "\n".join(lines[i+1:i+4])
                        if "![" not in nxt and "![" not in ln:
                            F.add("H07", "S2", "report", n, ln.strip(), None,
                                  f"[{key}] 자리표시만 있고 이미지가 없음 → _attachments/ 에 이미지 추가 필요", chapter)
                else:
                    fig_refs.append((n, key, chapter))
                if isinstance(chapter, int) and int(a) != chapter and fig_defs.get(key) == n:
                    F.add("H07", "S2", "report", n, ln.strip()[:120], None,
                          f"[{key}] 번호가 현재 장(제{chapter}장)과 다름", chapter)

        lines[i] = ln

    # H07: references to undefined figures/tables
    for n, key, ch in fig_refs:
        if key not in fig_defs:
            F.add("H07", "S2", "report", n, key, None, f"[{key}]를 참조하지만 원고에 해당 표·그림이 없음", ch)

    # H01: TOC vs body
    body_ch = {}
    for n, level, title, ch in headings:
        cm = CHAP_RE.search(title)
        if cm and level <= 2:
            body_ch.setdefault(int(cm.group(1)), (n, title))
    for n, num, t in toc:
        if num not in body_ch:
            F.add("H01", "S1", "report", n, t, None, f"목차의 제{num}장이 본문에 장 제목(H2)으로 없음", None)
        else:
            bn, bt = body_ch[num]
            a, b = norm_title(re.sub(r"제\s*\d+\s*장", "", t)), norm_title(re.sub(r"제\s*\d+\s*장", "", bt))
            if a != b and not (a in b or b in a):
                F.add("H01", "S2", "autofix_confirm", n, t, bt,
                      f"목차와 본문(line {bn}) 제{num}장 제목이 다름", num)

    # H03: footnotes
    text2 = "\n".join(lines)
    refs_order, ref_lines = [], {}
    defs, def_lines = {}, {}
    for i, ln in enumerate(lines, 1):
        dm = FN_DEF_RE.match(ln)
        if dm:
            defs[dm.group(1)] = dm.group(2).strip()
            def_lines[dm.group(1)] = i
            continue
        for m in FN_REF_RE.finditer(ln):
            lab = m.group(1)
            ref_lines.setdefault(lab, i)
            if lab not in refs_order:
                refs_order.append(lab)
    for lab in refs_order:
        if lab not in defs:
            F.add("H03", "S1", "report", ref_lines[lab], f"[^{lab}]", None, "각주 참조는 있으나 정의가 없음")
    for lab, d in defs.items():
        if lab not in ref_lines:
            F.add("H03", "S2", "report", def_lines[lab], f"[^{lab}]: {d[:60]}", None, "각주 정의는 있으나 본문 참조가 없음")
        elif not d:
            F.add("H03", "S1", "report", def_lines[lab], f"[^{lab}]:", None, "각주 내용이 비어 있음")
    # renumber in order of first reference
    mapping = {lab: str(k) for k, lab in enumerate(refs_order, 1)}
    unref = [lab for lab in defs if lab not in mapping]
    for lab in unref:
        mapping[lab] = str(len(mapping) + 1)
    if any(k != v for k, v in mapping.items()):
        changed = [f"{k}→{v}" for k, v in mapping.items() if k != v]
        F.add("H03", "S2", "autofix", None, f"{len(changed)}개 번호 변경", ", ".join(changed[:40]),
              "각주를 본문 등장 순서대로 1부터 연속 번호로 재부여")
        def ren_ref(m):
            return f"[^{mapping.get(m.group(1), m.group(1))}]"
        new = []
        for ln in lines:
            dm = FN_DEF_RE.match(ln)
            if dm:
                ln = f"[^{mapping.get(dm.group(1), dm.group(1))}]: {dm.group(2)}"
            else:
                ln = FN_REF_RE.sub(ren_ref, ln)
            new.append(ln)
        lines = new
    # non-footnote blocks inside footnote section
    first_def = min(def_lines.values()) if def_lines else None
    if first_def:
        last_def = max(def_lines.values())
        for i in range(first_def, last_def):
            ln = lines[i - 1]
            if HEAD_RE.match(ln) and not FN_DEF_RE.match(ln):
                F.add("H03", "S2", "report", i, ln, None, "각주 영역 안에 본문 블록(헤딩·그림)이 섞여 있음 → 본문으로 이동 필요")

    # H04: tables
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.lstrip().startswith("|"):
            start = i
            block = []
            while i < len(lines) and (lines[i].lstrip().startswith("|") or lines[i].lstrip().startswith("ㅣ")):
                block.append(i); i += 1
            # header col count
            def cols(s):
                return len([c for c in s.strip().strip("|").split("|")])
            hdr = cols(lines[block[0]])
            for k, j in enumerate(block):
                s = lines[j]
                if s.lstrip().startswith("ㅣ") or ("ㅣ" in s and s.count("|") < 2):
                    fixed = s.replace("ㅣ", "|")
                    F.add("H04", "S1", "autofix", j + 1, s, fixed, "표 구분자로 한글 'ㅣ' 사용 → '|'")
                    lines[j] = s = fixed
                if k == 1 and not re.fullmatch(r"\s*\|?(\s*:?-{3,}:?\s*\|)+\s*:?-*:?\s*\|?\s*", s):
                    fixed = "| " + " | ".join(["---"] * hdr) + " |"
                    F.add("H04", "S1", "autofix", j + 1, s, fixed, "표 구분선 형식 오류")
                    lines[j] = s = fixed
                c = cols(s)
                if c != hdr:
                    F.add("H04", "S2", "report", j + 1, s[:120], None, f"열 수 불일치 (헤더 {hdr}열, 이 행 {c}열)")
            # 빈 행: 모든 칸이 비어 있는 데이터 행 → 삭제
            data = block[2:]
            for j in data:
                if all(not c.strip() for c in lines[j].strip().strip("|").split("|")):
                    F.add("H04", "S1", "autofix", j + 1, lines[j][:80], "(삭제)", "표 안의 빈 행 삭제")
                    lines[j] = None
            data = [j for j in data if lines[j] is not None]
            # 열 서식 일관성: 한 열의 대부분이 굵게(**)인데 일부만 아니면 맞춤
            if len(data) >= 3:
                grid = [[c.strip() for c in lines[j].strip().strip("|").split("|")] for j in data]
                for col in range(min(len(r) for r in grid)):
                    cells = [(j, r[col]) for j, r in zip(data, grid) if r[col]]
                    bold = [x for x in cells if re.fullmatch(r"\*\*.+\*\*", x[1])]
                    plain = [x for x in cells if not re.fullmatch(r"\*\*.+\*\*", x[1])]
                    if cells and len(bold) / len(cells) >= 0.7 and 0 < len(plain) <= 2:
                        for j, cell in plain:
                            new_ln = lines[j].replace(cell, f"**{cell}**", 1)
                            F.add("H04", "S2", "autofix", j + 1, cell, f"**{cell}**",
                                  f"표 {col + 1}열 서식 통일 (같은 열 {len(bold)}/{len(cells)}칸이 굵게)")
                            lines[j] = new_ln
            continue
        i += 1

    # collapse 3+ blank lines
    out, blank = [], 0
    collapsed = 0
    for ln in lines:
        if ln is None:
            continue
        if ln.strip() == "":
            blank += 1
            if blank > 2:
                collapsed += 1
                continue
        else:
            blank = 0
        out.append(ln)
    if collapsed:
        F.add("H05", "S3", "autofix", None, f"빈 줄 {collapsed}개", None, "연속 빈 줄 3개 이상을 2개로 정리")
    return "\n".join(out), headings


# ---------- report ----------
def write_report(F, path, mdir, nlabels):
    items = F.items
    by_rule = Counter(x["rule"] for x in items)
    by_action = Counter(x["action"] for x in items)
    names = {"H01": "목차↔본문", "H02": "헤딩·강조 형식", "H03": "각주", "H04": "표",
             "H05": "마크업 잔여물", "H07": "표·그림 번호/이미지"}
    L = [f"# sw-hygiene 리포트", "",
         f"- 원고: `{mdir}`", f"- 실행: {datetime.datetime.now():%Y-%m-%d %H:%M}",
         f"- 총 {len(items)}건 · 자동 수정 {by_action.get('autofix',0)} · 확인 후 수정 {by_action.get('autofix_confirm',0)} · 확인 필요 {by_action.get('report',0)}"]
    if nlabels is not None:
        L.append(f"- 편집자 표시 {nlabels}건 → `labels/editor-marks.jsonl` (골든셋)")
    L += ["", "| 규칙 | 내용 | 건수 |", "|---|---|---|"]
    for r in sorted(by_rule):
        L.append(f"| {r} | {names.get(r, r)} | {by_rule[r]} |")
    L += ["", "## 확인이 필요한 항목", ""]
    for x in items:
        if x["action"] in ("report", "autofix_confirm"):
            loc = f"L{x['loc']['line']}" if x["loc"]["line"] else "-"
            b = (x["before"] or "").replace("|", "\\|").replace("\n", " ")[:80]
            L.append(f"- **{x['rule']}** {loc} — {x['reason']}  \n  `{b}`")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    mdir = sys.argv[1]
    fix = "--fix" in sys.argv
    src = os.path.join(mdir, "manuscript.md")
    text = open(src, encoding="utf-8").read()
    nlabels = None
    if "--labels" in sys.argv:
        nlabels = extract_labels(text, os.path.join(mdir, "labels", "editor-marks.jsonl"))
    F = Findings()
    new, _ = run(text, F)
    # findings.jsonl: replace previous hygiene entries
    fpath = os.path.join(mdir, "findings.jsonl")
    keep = []
    if os.path.exists(fpath):
        for l in open(fpath, encoding="utf-8"):
            if not l.strip():
                continue
            x = json.loads(l)
            # 이전 실행의 자동 수정 기록은 이력으로 남기고, 리포트형 지적만 이번 결과로 교체
            if x.get("stage") != STAGE or x.get("action") == "autofix":
                keep.append(l.rstrip("\n"))
    with open(fpath, "w", encoding="utf-8") as f:
        for l in keep:
            f.write(l + "\n")
        for x in F.items:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    write_report(F, os.path.join(mdir, "report", "hygiene.md"), mdir, nlabels)
    if fix and new != text:
        open(src, "w", encoding="utf-8").write(new if new.endswith("\n") else new + "\n")
    c = Counter(x["action"] for x in F.items)
    print(json.dumps({"findings": len(F.items), **c, "labels": nlabels, "fixed": fix}, ensure_ascii=False))


if __name__ == "__main__":
    main()
