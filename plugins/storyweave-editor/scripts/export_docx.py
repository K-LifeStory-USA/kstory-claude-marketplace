#!/usr/bin/env python3
"""편집본 전문을 Word(.docx)로 내보낸다. 옮겨 옴·편집 초안 표시는 【 】 머리말과 【여기까지】로 바꾼다.

사용: python3 export_docx.py <manuscript_dir> <out.docx> [--final]
  --final  표시 주석을 모두 빼고 깨끗한 최종본으로 만든다.
필요: pandoc, python-docx(색 입히기, 없으면 건너뜀). 그림은 _attachments/*.png가 있으면 png로 바꿔 넣는다.
"""
import sys, os, re, subprocess, tempfile

mdir, out = sys.argv[1], sys.argv[2]
FINAL = "--final" in sys.argv
t = open(os.path.join(mdir, "manuscript.md"), encoding="utf-8").read()
OPEN = re.compile(r'<!--\s*sw:(draft|moved)\s+(\S+)(?:\s+from="([^"]*)")?\s*-->')
CLOSE = re.compile(r"<!--\s*/sw:(draft|moved)\s*-->")
if FINAL:
    t = CLOSE.sub("", OPEN.sub("", t))
else:
    def op(m):
        lab = "【편집 초안 — 저자 확인 전까지 확정하지 않습니다】" if m.group(1) == "draft" else f"【옮겨 옴 — {m.group(3) or '편집자가 위치를 옮김'}에서】"
        return f'\n\n::: {{custom-style="{"편집초안" if m.group(1) == "draft" else "옮겨옴"}"}}\n**{lab}**\n:::\n\n'
    t = OPEN.sub(op, t)
    t = CLOSE.sub('\n\n::: {custom-style="표시끝"}\n**【여기까지】**\n:::\n\n', t)
t = re.sub(r"\n---\n", "\n\n* * *\n\n", t)                      # 표로 오인되는 구분선
att = os.path.join(os.path.abspath(mdir), "_attachments")
def img(m):
    p = m.group(1)
    png = re.sub(r"\.svg$", ".png", p)
    name = os.path.basename(png if os.path.exists(os.path.join(att, os.path.basename(png))) else p)
    return f"]({os.path.join(att, name)})"
t = re.sub(r"\]\((?:[^)]*/)?_attachments/([^)]+)\)", lambda m: img(m), t)
with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
    f.write(t); tmp = f.name
subprocess.run(["pandoc", tmp, "-f", "markdown+fenced_divs-yaml_metadata_block-multiline_tables-simple_tables-implicit_figures", "-o", out], check=True)
try:
    from docx import Document
    from docx.shared import RGBColor
    d = Document(out)
    col = {"【편": RGBColor(0x43, 0x38, 0xCA), "【옮": RGBColor(0x0E, 0x5A, 0x61), "【여": RGBColor(0x8A, 0x8C, 0x94)}
    for p in d.paragraphs:
        for k, c in col.items():
            if p.text.startswith(k):
                for r in p.runs: r.font.color.rgb = c
    d.save(out)
except ImportError:
    pass
print(out)
