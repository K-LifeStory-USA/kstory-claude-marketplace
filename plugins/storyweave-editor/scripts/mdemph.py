"""굵게(**) 표시가 CommonMark/Obsidian에서 실제로 렌더링되는지 검사하고, 안 되는 짝만 <b>…</b>로 바꾼다.

배경: CommonMark는 '**' 앞뒤 문자로 열기·닫기를 판단한다(flanking 규칙).
  바로 **참모(설계자)**다   → 닫는 ** 앞이 문장부호 ')', 뒤가 글자 '다' → 닫히지 않음 → 문단 전체가 굵게
  바로 **참모(설계자)** 다  → 렌더링은 되지만 '설계자) 다' 사이에 불필요한 공백
한국어는 조사가 바로 붙기 때문에 이 경우가 자주 생긴다. 원칙: 원고는 Markdown을 유지하고,
렌더링이 깨지는 짝만 <b>…</b>로 바꾼다(Obsidian·대부분의 렌더러 지원, docx 내보내기에서 굵게로 변환).
"""
import re
import unicodedata

RUN = re.compile(r"(?<!\*)\*\*(?!\*)")


def _punct(ch):
    return ch != "" and (unicodedata.category(ch).startswith("P") or unicodedata.category(ch).startswith("S"))


def _space(ch):
    return ch == "" or ch.isspace()


def flank(s, i):
    """i: '**' 시작 위치 → (열 수 있음, 닫을 수 있음)"""
    prev = s[i - 1] if i > 0 else ""
    nxt = s[i + 2] if i + 2 < len(s) else ""
    left = not _space(nxt) and (not _punct(nxt) or _space(prev) or _punct(prev))
    right = not _space(prev) and (not _punct(prev) or _space(nxt) or _punct(nxt))
    return left, right


def rendered_pairs(s):
    """CommonMark 방식으로 실제 짝이 지어지는 '**' 위치 쌍과 남는 위치."""
    runs = [m.start() for m in RUN.finditer(s)]
    stack, pairs = [], []
    for i in runs:
        can_open, can_close = flank(s, i)
        if can_close and stack:
            pairs.append((stack.pop(), i))
        elif can_open:
            stack.append(i)
    used = {p for pr in pairs for p in pr}
    return pairs, [i for i in runs if i not in used]


def is_broken(s):
    if s.lstrip().startswith("|") or s.lstrip().startswith("```"):
        return False
    if len(re.findall(r"(?<!\*)\*\*\*(?!\*)", s)) == 1 and "**" in s.replace("***", ""):
        return True  # '***첫째…**' : 굵게는 되지만 '*' 하나가 글자로 남음
    return bool(rendered_pairs(s)[1])


def fix(s):
    """깨진 굵게를 고친다. 반환: (새 줄, [변경 설명]).
    - 순서대로 짝지은 '**…**' 중 렌더링되지 않는 짝 → <b>…</b>
    - 홀수 개: 줄 맨 앞 '**'가 안 닫혔으면 첫 문장 끝에서 닫음, 헤딩·줄 끝의 남는 '**'는 삭제, 그 외는 리포트
    """
    if not is_broken(s):
        return s, []
    orig = s
    notes = []
    # '***첫째…**'처럼 굵게+기울임이 한쪽만 열린 경우 → 여분의 * 제거
    m3 = re.match(r"^(\s*)\*\*\*(?!\*)", s)
    if m3 and s.count("***") == 1:
        s = m3.group(1) + s[m3.end() - 2:]
        notes.append("짝 없는 * 하나 제거 (***→**)")
        if not is_broken(s):
            return s, notes
    # 앞뒤가 모두 공백인 '**'(열지도 닫지도 못함)는 삭제
    for i in reversed([m.start() for m in RUN.finditer(s)]):
        if flank(s, i) == (False, False):
            s = s[:i] + s[i + 2:].lstrip(" ") if (i == 0 or s[i - 1] == " ") else s[:i] + s[i + 2:]
            notes.append("떠 있는 ** 삭제")
    runs = [m.start() for m in RUN.finditer(s)]
    is_heading = s.lstrip().startswith("#")
    if len(runs) % 2 == 1:
        last = runs[-1]
        if is_heading or not s[last + 2:].strip():
            s = s[:last] + s[last + 2:]
            notes.append("짝 없는 ** 삭제 (헤딩·줄 끝)")
        elif runs[0] == len(s) - len(s.lstrip()) and len(runs) == 1:
            m = re.search(r"[다요][.!?]", s[runs[0] + 2:])
            if m:
                pos = runs[0] + 2 + m.end()
                s = s[:pos] + "**" + s[pos:]
                notes.append("줄 앞에서 시작한 굵게를 첫 문장 끝에서 닫음")
        if not notes:
            return orig, ["짝이 맞지 않는 ** — 의도한 범위 판단 필요 (리포트)"]
        runs = [m.start() for m in RUN.finditer(s)]
    # 순서대로 짝짓고, 렌더링되지 않는 짝은 <b>로
    out, last_end, changed = [], 0, 0
    pairs_ok, _ = rendered_pairs(s)
    ok = set(pairs_ok)
    for a, b in zip(runs[0::2], runs[1::2]):
        if (a, b) in ok:
            continue
        out.append(s[last_end:a]); out.append("<b>" + s[a + 2:b] + "</b>")
        last_end = b + 2; changed += 1
    if changed:
        out.append(s[last_end:])
        s = "".join(out)
        notes.append(f"렌더링되지 않는 굵게 {changed}곳 → <b>…</b>")
    if is_broken(s):
        return orig, ["짝이 맞지 않는 ** — 의도한 범위 판단 필요 (리포트)"]
    return s, notes
