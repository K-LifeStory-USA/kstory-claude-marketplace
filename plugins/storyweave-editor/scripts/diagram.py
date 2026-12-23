#!/usr/bin/env python3
"""도해 스펙(JSON) → SVG. 모든 도해가 같은 스타일(색·글꼴·여백)을 갖도록 한다.

사용: python3 diagram.py <spec.json> [<spec.json> ...] --out <_attachments 폴더>
스펙 공통: {"id": "fig-6-7", "caption": "그림 6-7. 제목", "type": ..., "note": "하단 주석(선택)"}
type
  columns  : {"columns":[{"title","tag","items":[...] }], "row_labels":[...], "footer": "..."}
  mapping  : {"left_title","right_title","pairs":[["원인","처방"],...], "center": "가운데 문구"}
  shift    : {"from":{"title","sub"}, "to":{"title","sub"}, "rows":[["항목","이전","이후"],...]}
  flow     : {"steps":[{"title","text"}], "banner": "..."}
원고에 있는 내용만 스펙으로 옮긴다. 수치 차트는 팩트체크에서 불일치가 없는 데이터만.
"""
import sys, os, json, html

W = 760
FONT = "'Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif"
C = {"ink": "#22262b", "muted": "#5b6672", "line": "#9aa5b1", "navy": "#1f3b5b", "navy_bg": "#e8eef6",
     "green": "#2f5d3a", "green_bg": "#eef4ec", "warm": "#7a4b17", "warm_bg": "#f6efe6", "panel": "#f4f6f8"}
ACC = [("navy", "navy_bg"), ("green", "green_bg"), ("warm", "warm_bg"), ("navy", "panel"), ("green", "panel")]
E = html.escape


def tw(s, size):
    """대략적인 글자 폭(px): 한글·전각 1.0em, 그 외 0.56em."""
    return sum(size * (1.0 if ord(ch) > 0x2E80 else 0.56) for ch in s)


def wrap(s, width, size):
    words, lines, cur = s.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if tw(t, size) <= width or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    out = []
    for ln in lines:  # 공백 없는 긴 덩어리 강제 분할
        while tw(ln, size) > width and len(ln) > 1:
            k = len(ln)
            while k > 1 and tw(ln[:k], size) > width:
                k -= 1
            out.append(ln[:k]); ln = ln[k:]
        out.append(ln)
    return out


def text(x, y, s, size=14, weight=400, color="ink", anchor="start", width=None, lh=1.45):
    lines = wrap(s, width, size) if width else [s]
    out = []
    for i, ln in enumerate(lines):
        out.append(f'<text x="{x:.0f}" y="{y + i * size * lh:.0f}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{C[color]}" text-anchor="{anchor}">{E(ln)}</text>')
    return "\n".join(out), len(lines) * size * lh


def box(x, y, w, h, fill="panel", stroke="line", rx=10, sw=1.5):
    return f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{rx}" fill="{C[fill]}" stroke="{C[stroke]}" stroke-width="{sw}"/>'


def arrow(x1, y1, x2, y2, color="line", dash=False):
    d = ' stroke-dasharray="6 5"' if dash else ""
    return f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{C[color]}" stroke-width="2" marker-end="url(#ar)"{d}/>'


def page(spec, body, h):
    cap = spec.get("caption", "")
    note = spec.get("note")
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h:.0f}" width="{W}" height="{h:.0f}" font-family="{FONT}">',
             f"<title>{E(cap)}</title>", f'<rect width="{W}" height="{h:.0f}" fill="#ffffff"/>',
             f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{C["line"]}"/></marker></defs>',
             body]
    if note:
        t, _ = text(W / 2, h - 18, note, 11, color="muted", anchor="middle")
        parts.append(t)
    parts.append("</svg>")
    return "\n".join(parts)


def r_columns(s):
    cols = s["columns"]; n = len(cols); gut = 14
    lab_w = 74 if s.get("row_labels") else 0
    x0 = 24 + lab_w
    cw = (W - x0 - 24 - gut * (n - 1)) / n
    y = 24
    body = []
    # 헤더
    hh = 0
    heads = []
    for i, c in enumerate(cols):
        t1, h1 = text(0, 0, c["title"], 16, 700, width=cw - 24)
        t2, h2 = (text(0, 0, c["tag"], 12, width=cw - 24) if c.get("tag") else ("", 0))
        heads.append((h1, h2)); hh = max(hh, h1 + h2 + 26)
    for i, c in enumerate(cols):
        x = x0 + i * (cw + gut); a, bg = ACC[i % len(ACC)]
        body.append(box(x, y, cw, hh, bg, a, sw=2))
        t, h1 = text(x + 12, y + 26, c["title"], 16, 700, a, width=cw - 24)
        body.append(t)
        if c.get("tag"):
            t, _ = text(x + 12, y + 26 + h1, c["tag"], 12, color="muted", width=cw - 24); body.append(t)
    y += hh + 10
    nrows = max(len(c["items"]) for c in cols)
    for r in range(nrows):
        rh = 0
        for c in cols:
            if r < len(c["items"]):
                _, h = text(0, 0, c["items"][r], 13, width=cw - 24); rh = max(rh, h + 20)
        if s.get("row_labels") and r < len(s["row_labels"]):
            t, _ = text(24, y + rh / 2 + 4, s["row_labels"][r], 12, 700, "muted", width=lab_w - 8); body.append(t)
        for i, c in enumerate(cols):
            if r < len(c["items"]):
                x = x0 + i * (cw + gut)
                body.append(box(x, y, cw, rh, "panel", "line", rx=6, sw=1))
                _, th = text(0, 0, c["items"][r], 13, width=cw - 24)
                t, _ = text(x + 12, y + (rh - th) / 2 + 13, c["items"][r], 13, width=cw - 24); body.append(t)
        y += rh + 8
    if s.get("footer"):
        _, h = text(0, 0, s["footer"], 14, 700, width=W - 96)
        body.append(arrow(W / 2, y + 2, W / 2, y + 26))
        y += 32
        body.append(box(24, y, W - 48, h + 24, "navy_bg", "navy", sw=2))
        t, _ = text(W / 2, y + 30, s["footer"], 14, 700, "navy", "middle", width=W - 96); body.append(t)
        y += h + 24
    return body, y + (44 if s.get("note") else 24)


def r_mapping(s):
    pairs = s["pairs"]; lw = rw = 290; lx, rx = 24, W - 24 - rw
    y = 24; body = []
    t, _ = text(lx + lw / 2, y + 16, s.get("left_title", ""), 15, 700, "warm", "middle"); body.append(t)
    t, _ = text(rx + rw / 2, y + 16, s.get("right_title", ""), 15, 700, "green", "middle"); body.append(t)
    if s.get("center"):
        t, _ = text(W / 2, y + 16, s["center"], 12, color="muted", anchor="middle", width=120); body.append(t)
    y += 36
    for l, r in pairs:
        _, h1 = text(0, 0, l, 14, width=lw - 28); _, h2 = text(0, 0, r, 14, width=rw - 28)
        h = max(h1, h2) + 26
        body.append(box(lx, y, lw, h, "warm_bg", "warm", sw=1.5)); body.append(box(rx, y, rw, h, "green_bg", "green", sw=1.5))
        t, _ = text(lx + 14, y + (h - h1) / 2 + 14, l, 14, 500, width=lw - 28); body.append(t)
        t, _ = text(rx + 14, y + (h - h2) / 2 + 14, r, 14, 500, width=rw - 28); body.append(t)
        body.append(arrow(lx + lw + 8, y + h / 2, rx - 8, y + h / 2))
        y += h + 12
    return body, y + (36 if s.get("note") else 14)


def r_shift(s):
    fw = 300; fx, tx = 24, W - 24 - fw; y = 24; body = []
    for x, side, (a, bg) in ((fx, s["from"], ("warm", "warm_bg")), (tx, s["to"], ("green", "green_bg"))):
        body.append(box(x, y, fw, 74, bg, a, sw=2))
        t, _ = text(x + fw / 2, y + 32, side["title"], 17, 700, a, "middle"); body.append(t)
        if side.get("sub"):
            t, _ = text(x + fw / 2, y + 56, side["sub"], 12, color="muted", anchor="middle"); body.append(t)
    body.append(arrow(fx + fw + 10, y + 37, tx - 10, y + 37, "navy"))
    if s.get("label"):
        t, _ = text(W / 2, y + 28, s["label"], 12, 700, "navy", "middle", width=tx - fx - fw - 20); body.append(t)
    y += 92
    for k, a, b in s.get("rows", []):
        _, h1 = text(0, 0, a, 13, width=fw - 28); _, h2 = text(0, 0, b, 13, width=fw - 28)
        h = max(h1, h2) + 20
        body.append(box(fx, y, fw, h, "panel", "line", rx=6, sw=1)); body.append(box(tx, y, fw, h, "panel", "line", rx=6, sw=1))
        t, _ = text(fx + 14, y + (h - h1) / 2 + 13, a, 13, width=fw - 28); body.append(t)
        t, _ = text(tx + 14, y + (h - h2) / 2 + 13, b, 13, width=fw - 28); body.append(t)
        t, _ = text(W / 2, y + h / 2 + 5, k, 12, 700, "muted", "middle", width=tx - fx - fw - 16); body.append(t)
        y += h + 8
    return body, y + (36 if s.get("note") else 16)


def r_flow(s):
    st = s["steps"]; n = len(st); gap = 26
    bw = (W - 48 - gap * (n - 1)) / n
    y = 24; body = []
    if s.get("banner"):
        _, h = text(0, 0, s["banner"], 15, 700, width=W - 80)
        body.append(f'<rect x="24" y="{y}" width="{W - 48}" height="{h + 22:.0f}" rx="10" fill="{C["navy"]}"/>')
        t, _ = text(W / 2, y + 28, s["banner"], 15, 700, anchor="middle", width=W - 80)
        body.append(t.replace(f'fill="{C["ink"]}"', 'fill="#ffffff"')); y += h + 40
    hmax = 0
    for p in st:
        _, h1 = text(0, 0, p["title"], 15, 700, width=bw - 20); _, h2 = text(0, 0, p.get("text", ""), 12, width=bw - 20)
        hmax = max(hmax, h1 + h2 + 34)
    for i, p in enumerate(st):
        x = 24 + i * (bw + gap); a, bg = ACC[min(i, len(ACC) - 1)] if i < 3 else ("green", "green_bg")
        body.append(box(x, y, bw, hmax, bg, a, sw=2))
        t, h1 = text(x + 10, y + 26, p["title"], 15, 700, a, width=bw - 20); body.append(t)
        if p.get("text"):
            t, _ = text(x + 10, y + 30 + h1, p["text"], 12, width=bw - 20); body.append(t)
        if i < n - 1:
            body.append(arrow(x + bw + 3, y + hmax / 2, x + bw + gap - 3, y + hmax / 2))
    y += hmax
    return body, y + (44 if s.get("note") else 24)


R = {"columns": r_columns, "mapping": r_mapping, "shift": r_shift, "flow": r_flow}

if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--out") + 1]
    os.makedirs(out, exist_ok=True)
    for p in [a for a in sys.argv[1:] if a.endswith(".json")]:
        specs = json.load(open(p, encoding="utf-8"))
        for spec in (specs if isinstance(specs, list) else [specs]):
            body, h = R[spec["type"]](spec)
            svg = page(spec, "\n".join(body), h)
            fp = os.path.join(out, spec["id"] + ".svg")
            open(fp, "w", encoding="utf-8").write(svg)
            json.dump(spec, open(os.path.join(out, spec["id"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(fp)
