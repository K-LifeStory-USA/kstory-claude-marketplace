"""공통 텍스트 유틸: 본문 영역 추출, 문단·문장 분리."""
import re

TAG_RE = re.compile(r"<[^>]+>")
FN_RE = re.compile(r"\[\^[^\]]+\]")
END_MARKERS = ("# 참고문헌",)          # 이 헤딩부터는 본문 분석 제외


def body_lines(text):
    """(line_no, line) 목록. 참고문헌 이후·표·헤딩·각주 정의·코드는 제외."""
    out, in_code = [], False
    for i, ln in enumerate(text.split("\n"), 1):
        if any(ln.startswith(m) for m in END_MARKERS):
            break
        s = ln.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not s or s.startswith("#") or s.startswith("|") or s.startswith("[^") \
                or s.startswith("---") or s.startswith(">") or s.startswith("!["):
            continue
        out.append((i, ln))
    return out


def clean(s):
    s = TAG_RE.sub("", s)
    s = FN_RE.sub("", s)
    s = s.replace("**", "").replace("\\", "")
    return s.strip()


def sentences(s):
    s = clean(s)
    parts = re.split(r"(?<=[.!?])\s+", s)
    return [p.strip() for p in parts if len(p.strip()) > 4]


PARTICLES = ("에서는", "으로는", "에게서", "에서", "으로", "에게", "까지", "부터", "보다", "처럼", "마저", "조차",
             "이다", "에는", "와의", "과의", "은", "는", "이", "가", "을", "를", "의", "에", "와", "과", "도", "로", "만")


def stem(tok):
    tok = re.sub(r"[^\w가-힣]", "", tok)
    for p in PARTICLES:
        if tok.endswith(p) and len(tok) > len(p) + 1:
            return tok[: -len(p)]
    return tok
