#!/usr/bin/env python3
"""sw-lineage: 수치 Claim 추출 → 주제·기준연도별로 묶어 내부 불일치 탐지 (규칙 L01, L02).

사용: python3 lineage.py <manuscript_dir> [--topics <topics.json>]
  topics.json 없으면 기본 주제 사전 사용. 원고별 주제는 <manuscript_dir>/lineage-topics.json 으로 추가.
출력:
  claims.json        nodes(수치 claim) + groups(주제·연도 묶음) + conflicts
                     (LLM이 추출한 비수치 claim 은 SKILL.md 절차대로 nodes 에 extracted_by=llm 으로 추가)
  findings.jsonl     stage=lineage 항목 교체
  report/lineage.md
"""
import sys, os, re, json
from collections import defaultdict, OrderedDict

DEFAULT_TOPICS = {
    "국가채무비율": {"kw": r"국가\s?채무|채무\s?비율", "unit": "%"},
    "합계출산율": {"kw": r"출산율", "unit": "명"},
    "1인당 GDP": {"kw": r"1인당\s?(GDP|국민소득|GNI)", "unit": "USD"},
    "에너지 수입 의존도": {"kw": r"에너지[^.\n]{0,20}수입|수입[^.\n]{0,10}의존", "unit": "%"},
    "GDP 성장률": {"kw": r"성장률", "unit": "%"},
}
NUM = r"\$?\s?-?\d[\d,]*(?:\.\d+)?\s?(?:[~\-–]\s?\$?\d[\d,]*(?:\.\d+)?)?"
SENT_PAIR = re.compile(r"((?:19|20)\d{2})\s?년(?:[^0-9.\n]{0,14}?)\s?(" + NUM + r")\s?(%|명|만 달러|달러)?")
YEAR_CELL = re.compile(r"((?:19|20)\d{2})")
FN = re.compile(r"\[\^([^\]]+)\]")


def parse_val(s):
    s = s.replace("$", "").replace(",", "").replace(" ", "")
    m = re.split(r"[~\-–]", s)
    try:
        nums = [float(x) for x in m if x not in ("",)]
    except ValueError:
        return None
    return (min(nums), max(nums)) if nums else None


def main():
    mdir = sys.argv[1]
    topics = dict(DEFAULT_TOPICS)
    extra = os.path.join(mdir, "lineage-topics.json")
    if os.path.exists(extra):
        topics.update(json.load(open(extra, encoding="utf-8")))
    lines = open(os.path.join(mdir, "manuscript.md"), encoding="utf-8").read().split("\n")
    # 장 위치 추적
    chap, chap_of = None, {}
    for i, ln in enumerate(lines, 1):
        m = re.match(r"^#{1,2}\s.*?(제\s?\d+\s?장|\[부록\s?\d\]|프롤로그|에필로그)", ln)
        if m:
            chap = m.group(1).replace(" ", "")
        chap_of[i] = chap
    nodes = []
    stop = next((i for i, l in enumerate(lines, 1) if l.startswith("# 참고문헌")), len(lines) + 1)
    def table_ctx(i):
        j = i - 1
        while j > 0 and lines[j - 1].lstrip().startswith("|"):
            j -= 1
        return "\n".join(lines[max(0, j - 5):j + 1])  # 캡션·헤딩 + 헤더 행

    for i, ln in enumerate(lines, 1):
        if ln.startswith("[^"):
            continue
        if ln.lstrip().startswith("|"):
            cells = [c.strip(" *") for c in ln.strip().strip("|").split("|")]
            if len(cells) >= 2 and YEAR_CELL.fullmatch(cells[0][:4] or ""):
                ctx = table_ctx(i)
                for tname, t in topics.items():
                    if re.search(t["kw"], ctx):
                        v = parse_val(cells[1].replace("%", "").replace("명", "").strip(" *"))
                        if v:
                            nodes.append({"topic": tname, "as_of": cells[0][:4], "value": v, "raw": cells[1],
                                          "unit": t["unit"], "line": i, "kind": "table", "chapter": chap_of[i],
                                          "note": cells[2] if len(cells) > 2 else "", "cites": FN.findall(ln)})
                        break
            continue
        if i >= stop:
            continue
        kws = [(m.start(), tname) for tname, t in topics.items() for m in re.finditer(t["kw"], ln)]
        if not kws:
            continue
        last_topic = None
        for m in SENT_PAIR.finditer(ln):
            prev = [k for k in kws if k[0] <= m.start()]
            tname = max(prev)[1] if prev else min(kws)[1]
            unit = m.group(3)
            want = topics[tname]["unit"]
            if unit and not ((want == "%" and unit == "%") or (want == "명" and unit == "명") or
                             (want == "USD" and "달러" in unit)):
                continue
            v = parse_val(m.group(2))
            if v:
                nodes.append({"topic": tname, "as_of": m.group(1), "value": v, "raw": m.group(2).strip() + (unit or ""),
                              "unit": topics[tname]["unit"], "line": i, "kind": "text", "chapter": chap_of[i],
                              "context": ln.strip()[max(0, m.start() - 40): m.end() + 40],
                              "cites": FN.findall(ln)})
    # 중복 제거
    seen, uniq = set(), []
    for n in nodes:
        k = (n["topic"], n["as_of"], n["line"], n["value"])
        if k not in seen:
            seen.add(k); uniq.append(n)
    for k, n in enumerate(uniq, 1):
        n["id"] = f"c-{k:03d}"; n["extracted_by"] = "script"; n["value"] = list(n["value"])
    groups = defaultdict(list)
    for n in uniq:
        groups[f"{n['topic']}|{n['as_of']}"].append(n["id"])
    by_id = {n["id"]: n for n in uniq}
    conflicts = []
    for g, ids in groups.items():
        vals = {tuple(by_id[x]["value"]) for x in ids}
        if len(vals) > 1:
            conflicts.append({"group": g, "nodes": ids,
                              "values": [f"{by_id[x]['raw']} (L{by_id[x]['line']}, {by_id[x]['chapter'] or '-'})" for x in ids]})
    # 시계열 역행 점검(같은 표 안에서 '증가세'라면서 감소)은 LLM 검토로 넘김
    out = {"nodes": list(uniq), "groups": dict(groups), "conflicts": conflicts}
    cpath = os.path.join(mdir, "claims.json")
    if os.path.exists(cpath):  # LLM 노드 유지
        old = json.load(open(cpath, encoding="utf-8"))
        out["nodes"] += [n for n in old.get("nodes", []) if n.get("extracted_by") == "llm"]
        out["llm_conflicts"] = old.get("llm_conflicts", [])
    json.dump(out, open(cpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # findings
    F = []
    for c in conflicts:
        F.append(OrderedDict(id=f"l-{len(F)+1:04d}", stage="lineage", rule="L01", school=[], severity="S1",
                             action="report", loc={"line": by_id[c["nodes"][0]]["line"]},
                             before=" / ".join(c["values"]), after=None,
                             reason=f"같은 Claim({c['group'].replace('|', ' ')})의 값이 원고 안에서 다름"))
    for n in uniq:
        if n["kind"] == "text" and not n["cites"]:
            F.append(OrderedDict(id=f"l-{len(F)+1:04d}", stage="lineage", rule="L02", school=[], severity="S2",
                                 action="comment", loc={"line": n["line"]}, before=n.get("context", n["raw"]),
                                 after=None, reason="본문 수치에 출처 각주 없음"))
    # L04: 정부명·재임 기간 표기 검증 (profiles/reference/kr-administrations.json)
    admins_ref = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "profiles", "reference", "kr-administrations.json")
    admin_issues = []
    if os.path.exists(admins_ref):
        ref = json.load(open(admins_ref, encoding="utf-8"))["administrations"]
        for i, ln in enumerate(lines, 1):
            for a in ref:
                for m in re.finditer(re.escape(a["name"]) + r"[^()\n|]{0,8}\(\s*((?:19|20)\d{2})\s*s?\s*(?:[-–~]\s*((?:19|20)?\d{2})?)?\s*\)", ln):
                    if not re.search(r"[-–~]|\ds\b", m.group(0)):
                        continue  # 단일 연도는 저서·자료 연도일 가능성 → 제외
                    st = int(m.group(1)); en = m.group(2)
                    if en:
                        en = int(en) if len(en) == 4 else (st // 100) * 100 + int(en)
                        if en < st:
                            en += 100
                    exp_en = a["end"]
                    bad = []
                    if st != a["start"] and not m.group(0).rstrip(")").strip().endswith("s"):
                        bad.append(f"시작 {st} → {a['start']}")
                    if en is None and "-" in m.group(0) and exp_en is not None:
                        bad.append(f"'현재'로 표기했지만 {exp_en}년 종료")
                    elif en is not None and exp_en is not None and en != exp_en:
                        bad.append(f"종료 {en} → {exp_en}")
                    if bad:
                        admin_issues.append({"line": i, "text": m.group(0), "name": a["name"],
                                             "expected": f"{a['start']}–{exp_en or ''}", "detail": a.get("detail", ""), "issues": bad})
    out["admin_issues"] = admin_issues
    json.dump(out, open(cpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for x in admin_issues:
        F.append(OrderedDict(id=f"l-{len(F)+1:04d}", stage="lineage", rule="L04", school=[], severity="S1", action="report",
                             loc={"line": x["line"]}, before=x["text"], after=f"{x['name']} ({x['expected']})",
                             reason="재임 기간 표기 오류: " + ", ".join(x["issues"]) + (f" ({x['detail']})" if x["detail"] else "")))
    fpath = os.path.join(mdir, "findings.jsonl")
    keep = [l for l in open(fpath, encoding="utf-8") if l.strip() and json.loads(l).get("stage") != "lineage"] \
        if os.path.exists(fpath) else []
    with open(fpath, "w", encoding="utf-8") as f:
        f.writelines(keep)
        for x in F:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    # report
    R = ["# sw-lineage 리포트", "", f"- 수치 Claim {len(uniq)}개, 주제·연도 묶음 {len(groups)}개, 불일치 {len(conflicts)}건", "",
         "## 불일치 (L01)", ""]
    for c in conflicts:
        R.append(f"- **{c['group'].replace('|', ' · ')}**: " + " ↔ ".join(c["values"]))
    if admin_issues:
        R += ["", "## 정부명·재임 기간 (L04)", ""] + [f"- L{x['line']} `{x['text']}` → {x['name']} ({x['expected']}) — {', '.join(x['issues'])}" for x in admin_issues]
    R += ["", "## 주제별 값", ""]
    for t in topics:
        rows = sorted([n for n in uniq if n["topic"] == t], key=lambda n: (n["as_of"], n["line"]))
        if rows:
            R.append(f"### {t}")
            R += [f"- {n['as_of']}: {n['raw']} (L{n['line']}, {n['chapter'] or '-'}, {n['kind']})" for n in rows]
            R.append("")
    os.makedirs(os.path.join(mdir, "report"), exist_ok=True)
    open(os.path.join(mdir, "report", "lineage.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
    print(json.dumps({"claims": len(uniq), "conflicts": len(conflicts), "L04": len(admin_issues), "L02": sum(1 for x in F if x["rule"] == "L02")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
