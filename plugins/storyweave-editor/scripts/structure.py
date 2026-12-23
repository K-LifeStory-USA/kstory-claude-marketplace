#!/usr/bin/env python3
"""sw-structure 보조 스크립트: 구조 편집(developmental edit)을 위한 장 분리·지표·연결부 추출, 성적표 렌더링.

사용:
  python3 structure.py <manuscript_dir> prepare      # 장 분리, 지표, 연결부, 약속 원문 추출
  python3 structure.py <manuscript_dir> render       # 장별 평가 JSON + book.json → report/structure.md, 성적표 SVG

prepare 출력 (report/structure/)
  sections/<id>.md   장별 본문 (줄 번호 포함) — LLM 평가 입력
  metrics.json       장별 지표: 분량, 문단, 소제목, 각주, 수치 Claim, 증언, 그림·표, 반복 코멘트
  transitions.json   N장 마지막 2문단 ↔ N+1장 첫 2문단
  promises.md        프롤로그·목차·PART 도입 원문 (약속–이행 표의 입력)
render 입력
  chapters/<id>.json LLM 장별 평가 (SKILL.md 형식)
  book.json          책 단위 종합 (약속–이행, 연결, 약한 장, 재구성 제안)
"""
import sys, os, re, json

mdir, cmd = sys.argv[1], sys.argv[2]
out = os.path.join(mdir, "report", "structure")
os.makedirs(os.path.join(out, "sections"), exist_ok=True)
os.makedirs(os.path.join(out, "chapters"), exist_ok=True)
L = open(os.path.join(mdir, "manuscript.md"), encoding="utf-8").read().split("\n")


def clean(s):
    return re.sub(r"\[\^\d+\]|<[^>]+>|\*\*|\\", "", s).strip()


def is_prose(l):
    s = l.strip()
    return bool(s) and not s.startswith(("#", "|", "![", "[^", "---", "*그림", "*표", "- ", "* ")) and not re.fullmatch(r"\\?\[(그림|표)[^\]]*\\?\]\s*", s)


# ---------- 장 분리 ----------
def split():
    secs, cur, part = [], None, None
    for i, l in enumerate(L, 1):
        if l.startswith("# 참고문헌"):
            break
        h1 = re.match(r"^#\s+(.*)", l)
        h2 = re.match(r"^##\s+(.*)", l)
        title = None
        if h1:
            t = clean(h1.group(1))
            if t.startswith("차례"):
                cur = {"id": "toc", "kind": "toc", "title": "차례", "start": i}
            elif t.startswith("PART"):
                part = t
                cur = {"id": f"part{len([s for s in secs if s['kind'] == 'part']) + 1}", "kind": "part", "title": t, "start": i}
            elif "프롤로그" in t:
                cur = {"id": "prologue", "kind": "prologue", "title": t, "start": i}
            elif "에필로그" in t:
                cur = {"id": "epilogue", "kind": "epilogue", "title": t, "start": i}
            else:
                cur = None
            if cur:
                secs.append(cur)
            continue
        if h2:
            m = re.search(r"제\s*(\d+)\s*장", h2.group(1))
            if m:
                cur = {"id": f"ch{int(m.group(1))}", "kind": "chapter", "num": int(m.group(1)),
                       "title": clean(h2.group(1)), "part": part, "start": i}
                secs.append(cur)
    for a, b in zip(secs, secs[1:] + [None]):
        a["end"] = (b["start"] - 1) if b else next((i for i, l in enumerate(L, 1) if l.startswith("# 참고문헌")), len(L)) - 1
    return secs


secs = split()

if cmd == "prepare":
    F = [json.loads(l) for l in open(os.path.join(mdir, "findings.jsonl"), encoding="utf-8")] \
        if os.path.exists(os.path.join(mdir, "findings.jsonl")) else []
    claims = json.load(open(os.path.join(mdir, "claims.json"), encoding="utf-8")).get("nodes", []) \
        if os.path.exists(os.path.join(mdir, "claims.json")) else []
    metrics = []
    for s in secs:
        rng = range(s["start"], s["end"] + 1)
        prose = [(i, L[i - 1]) for i in rng if is_prose(L[i - 1])]
        text = "\n".join(f"L{i}: {L[i - 1]}" for i in rng if L[i - 1].strip())
        open(os.path.join(out, "sections", f"{s['id']}.md"), "w", encoding="utf-8").write(f"# {s['title']}\n\n{text}\n")
        if s["kind"] in ("toc",):
            continue
        m = {"id": s["id"], "kind": s["kind"], "title": s["title"], "lines": [s["start"], s["end"]],
             "chars": sum(len(clean(l)) for _, l in prose), "paras": len(prose),
             "subsections": sum(1 for i in rng if L[i - 1].startswith("### ")),
             "footnotes": sum(len(re.findall(r"\[\^\d+\]", L[i - 1])) for i in rng),
             "figures_tables": sum(1 for i in rng if re.match(r"^(!\[|\*\*?\\?\[(표|그림)|#+\s*\\?\[(표|그림))", L[i - 1].strip())),
             "numeric_claims": sum(1 for c in claims if c.get("line") in rng or any(x in rng for x in c.get("lines", []))),
             "testimony_paras": sum(1 for _, l in prose if re.search(r"필자|나는 |내가 |저자", l)),
             "repeat_comments": sum(1 for f in F if f.get("action") == "comment" and f.get("loc", {}).get("line") in rng
                                    and re.search(r"R0[13]", f.get("rule") or "")),
             "structure_comments": sum(1 for f in F if f.get("action") == "comment" and f.get("loc", {}).get("line") in rng
                                       and re.search(r"C0[1-5]|M01|A06|A15", f.get("rule") or ""))}
        metrics.append(m)
    chs = [m for m in metrics if m["kind"] == "chapter"]
    avg = sum(m["chars"] for m in chs) / max(1, len(chs))
    for m in metrics:
        m["length_vs_avg"] = round(m["chars"] / avg, 2) if m["kind"] == "chapter" else None
        m["evidence_per_1k"] = round((m["footnotes"] + m["numeric_claims"]) / max(1, m["chars"]) * 1000, 2)
    json.dump({"chapters_avg_chars": round(avg), "sections": metrics}, open(os.path.join(out, "metrics.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    # 연결부
    order = [s for s in secs if s["kind"] in ("prologue", "chapter", "epilogue")]
    trans = []
    for a, b in zip(order, order[1:]):
        pa = [L[i - 1] for i in range(a["start"], a["end"] + 1) if is_prose(L[i - 1]) and len(clean(L[i - 1])) >= 30]
        pb = [L[i - 1] for i in range(b["start"], b["end"] + 1) if is_prose(L[i - 1]) and len(clean(L[i - 1])) >= 30]
        trans.append({"from": a["id"], "to": b["id"], "from_title": a["title"], "to_title": b["title"],
                      "end_of_from": [clean(x) for x in pa[-2:]], "start_of_to": [clean(x) for x in pb[:2]]})
    json.dump(trans, open(os.path.join(out, "transitions.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 약속 원문
    P = []
    for s in secs:
        if s["kind"] in ("prologue", "toc", "part"):
            P.append(open(os.path.join(out, "sections", f"{s['id']}.md"), encoding="utf-8").read())
    open(os.path.join(out, "promises.md"), "w", encoding="utf-8").write("\n\n".join(P))
    print(json.dumps({"sections": [(m["id"], m["chars"]) for m in metrics], "transitions": len(trans)}, ensure_ascii=False))

elif cmd == "render":
    met = {m["id"]: m for m in json.load(open(os.path.join(out, "metrics.json"), encoding="utf-8"))["sections"]}
    chd = os.path.join(out, "chapters")
    chs = sorted([json.load(open(os.path.join(chd, f), encoding="utf-8")) for f in os.listdir(chd) if f.endswith(".json")],
                 key=lambda c: (c["id"] != "prologue", c["id"] == "epilogue", int(re.sub(r"\D", "", c["id"]) or 0)))
    book = json.load(open(os.path.join(out, "book.json"), encoding="utf-8"))
    crit = book["criteria"]  # [{"key","name","school"}]
    # 성적표 SVG (heatmap)
    E = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    col_w, row_h, lab_w = 82, 34, 240
    W = lab_w + col_w * len(crit) + 130
    H = 70 + row_h * len(chs) + 50
    color = {1: "#f3c4bd", 2: "#f7dcc0", 3: "#f4f1e4", 4: "#d9ecd9", 5: "#b9dcbf"}
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="\'Noto Sans KR\',\'Apple SD Gothic Neo\',sans-serif">',
           f'<rect width="{W}" height="{H}" fill="#fff"/>']
    for j, c in enumerate(crit + [{"name": "분량", "school": "지표"}]):
        x = lab_w + j * col_w + col_w / 2
        svg.append(f'<text x="{x}" y="30" font-size="12" font-weight="700" fill="#22262b" text-anchor="middle">{E(c["name"])}</text>')
        svg.append(f'<text x="{x}" y="47" font-size="10" fill="#6b7280" text-anchor="middle">{E(c["school"])}</text>')
    for i, c in enumerate(chs):
        y = 60 + i * row_h
        svg.append(f'<text x="14" y="{y + 22}" font-size="12" fill="#22262b">{E(c["label"])}</text>')
        for j, k in enumerate(crit):
            v = c["scores"].get(k["key"])
            x = lab_w + j * col_w
            svg.append(f'<rect x="{x + 3}" y="{y + 3}" width="{col_w - 6}" height="{row_h - 6}" rx="5" fill="{color.get(round(v) if v else 3, "#eee")}"/>')
            svg.append(f'<text x="{x + col_w / 2}" y="{y + 22}" font-size="13" font-weight="700" fill="#22262b" text-anchor="middle">{v if v is not None else "–"}</text>')
        m = met.get(c["id"], {})
        x = lab_w + len(crit) * col_w
        r = m.get("length_vs_avg")
        svg.append(f'<text x="{x + col_w / 2}" y="{y + 22}" font-size="12" fill="#22262b" text-anchor="middle">{m.get("chars", "")}자{f" ({r}×)" if r else ""}</text>')
    svg.append(f'<text x="14" y="{H - 16}" font-size="11" fill="#6b7280">1–5점 (5 = 이 장르의 좋은 책 수준). 색: 빨강 약함 · 초록 강함. 분량의 ×는 장 평균 대비.</text>')
    svg.append("</svg>")
    att = os.path.join(mdir, "_attachments")
    open(os.path.join(att, "fig-0-2-structure-scorecard.svg"), "w", encoding="utf-8").write("\n".join(svg))
    # 리포트
    R = ["# 구조 편집 리포트 (sw-structure)", "", f"- 책의 핵심 주장: **{book['thesis']}**", f"- 평가 기준: " + " · ".join(f"{c['name']}({c['school']})" for c in crit), "",
         "![장별 성적표](../_attachments/fig-0-2-structure-scorecard.svg)", "", "## 총평", "", book["summary"], "",
         "## 약속–이행", "", "| 약속 (프롤로그·목차) | 이행하는 장 | 판정 |", "|---|---|---|"]
    R += [f"| {p['promise']} | {', '.join(p['delivered_in']) or '—'} | {p['verdict']} |" for p in book["promises"]]
    R += ["", "## 장 사이 연결", "", "| 연결 | 점수 | 근거 |", "|---|---|---|"]
    R += [f"| {t['from']} → {t['to']} | {t['score']} | {t['note']} |" for t in book["transitions"]]
    R += ["", "## 약한 장 (장끼리 비교)", ""] + [f"{k + 1}. **{w['id']}** — {w['why']}" for k, w in enumerate(book["weak_ranking"])]
    R += ["", "## 재구성 제안", "", "| 제안 | 대상 | 이유 | 기대 효과 |", "|---|---|---|---|"]
    R += [f"| {r['action']} | {r['target']} | {r['why']} | {r['effect']} |" for r in book["restructure"]]
    R += ["", "## 장별 상세", ""]
    for c in chs:
        m = met.get(c["id"], {})
        R += [f"### {c['label']}", "", f"- 핵심 문장: {c['governing_thought']}",
              f"- 지표: {m.get('chars')}자 · 문단 {m.get('paras')} · 각주 {m.get('footnotes')} · 수치 {m.get('numeric_claims')} · 증언 문단 {m.get('testimony_paras')} · 반복 코멘트 {m.get('repeat_comments')}",
              "- 근거 구조:"] + [f"  - {s['point']} — 증거: {s['evidence']}" for s in c.get("supports", [])]
        R += [f"- 강점: {c['strength']}", f"- 약점: {c['weakness']}", f"- 보강 제안: {c['fix']}", ""]
    open(os.path.join(mdir, "report", "structure.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
    F = [json.loads(l) for l in open(os.path.join(mdir, "findings.jsonl"), encoding="utf-8")]
    F = [f for f in F if f["stage"] != "structure"]
    for k, r in enumerate(book["restructure"], 1):
        F.append({"id": f"s-{k:04d}", "stage": "structure", "rule": "D01", "school": [], "severity": "S2", "action": "comment",
                  "loc": {"line": r.get("line")}, "before": r["target"], "after": r["action"], "reason": r["why"]})
    with open(os.path.join(mdir, "findings.jsonl"), "w", encoding="utf-8") as f:
        for x in F:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print("report/structure.md, _attachments/fig-0-2-structure-scorecard.svg")
