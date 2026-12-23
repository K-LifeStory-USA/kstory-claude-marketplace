#!/usr/bin/env python3
"""sw-round-edit: 구조 작업(옮기기·편집 초안)과 표시 주석 관리.

사용
  python3 blocks.py <manuscript_dir> plan <plan.json> [--dry]   계획 적용 + report/<round>-struct.json 기록
  python3 blocks.py <manuscript_dir> list                        표시 주석 목록
  python3 blocks.py <manuscript_dir> strip [--out file.md]       표시 주석을 뺀 최종 원고 (기본: 화면 출력 없이 manuscript.final.md)

plan.json
{
  "round": "r2",
  "ops": [
    {"src": "s-0003", "op": "move", "start": "### '카드 사태'", "end": "# PART III",
     "to_before": "### 정책 의사결정 삼각축의 시사점", "from": "4장 끝", "why": "6장의 내부자 실패 사례로"},
    {"src": "s-0001", "op": "draft", "before": "의료의 공공성을 지키기 위해", "file": "drafts/s-0001.md",
     "why": "저자 답변(q3)으로 증언 2문단 초안", "ask": "기억나는 장면을 더해 주세요"}
  ]
}
- start/end/to_before/before/after는 줄의 앞부분(접두어)으로 찾는다. 같은 접두어가 두 곳이면 멈춘다.
- move: start 줄부터 end 줄 직전까지(end 없으면 같은 단계 이하의 다음 제목 직전까지) 옮긴다.
  바로 앞의 구분선(---)은 함께 지운다. 옮긴 덩어리는 <!-- sw:moved … --> 표시로 감싼다.
- draft: file(또는 text)의 내용을 <!-- sw:draft … --> 표시로 감싸 before 줄 앞(또는 after 줄 뒤)에 넣는다.
- 각 op에 confirm(true)·ask를 넣으면 포털 카드에 "꼭 확인"으로 나온다.
표시 주석은 마크다운 화면에 보이지 않고, portal_build·인쇄본이 '옮겨 옴'·'편집 초안' 상자로 그린다.
최종본을 만들 때 strip으로 뺀다.
"""
import sys, os, re, json

mdir, cmd = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(mdir, *a)
MP = P("manuscript.md")
L = open(MP, encoding="utf-8").read().split("\n")
OPEN = re.compile(r'^<!--\s*sw:(draft|moved)\s+(\S+)(?:\s+from="([^"]*)")?\s*-->\s*$')
CLOSE = re.compile(r"^<!--\s*/sw:(draft|moved)\s*-->\s*$")

def find(prefix, lo=0):
    hits = [i for i in range(lo, len(L)) if L[i].startswith(prefix)]
    if not hits: raise SystemExit(f"찾지 못함: {prefix!r}")
    if len(hits) > 1: raise SystemExit(f"두 곳 이상: {prefix!r} (줄 {[h + 1 for h in hits]}) — 접두어를 더 길게")
    return hits[0]

def trim(block):
    while block and not block[0].strip(): block.pop(0)
    while block and not block[-1].strip(): block.pop()
    return block

if cmd == "list":
    for i, s in enumerate(L, 1):
        m = OPEN.match(s)
        if m: print(f"L{i}\t{m.group(1)}\t{m.group(2)}\t{m.group(3) or ''}\t{L[i].strip()[:60] if i < len(L) else ''}")
    raise SystemExit(0)

if cmd == "strip":
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else P("manuscript.final.md")
    t = "\n".join(s for s in L if not (OPEN.match(s) or CLOSE.match(s)))
    t = re.sub(r"\n{4,}", "\n\n\n", t)
    open(out, "w", encoding="utf-8").write(t)
    print(out); raise SystemExit(0)

if cmd != "plan": raise SystemExit(__doc__)
plan = json.load(open(sys.argv[3], encoding="utf-8"))
DRY = "--dry" in sys.argv
rid = plan.get("round", "r2")
log = []
meta = lambda o: {k: o[k] for k in ("confirm", "ask") if k in o}
for o in plan["ops"]:
    src = o["src"]
    if o["op"] == "move":
        s = find(o["start"])
        if o.get("end"):
            e = find(o["end"], s + 1)
        else:
            lv = len(re.match(r"^(#*)", L[s]).group(1)) or 6
            e = next((k for k in range(s + 1, len(L)) if re.match(r"^#{1,%d}\s" % lv, L[k])), len(L))
        block = trim(L[s:e])
        a = s
        k = s - 1
        while k >= 0 and not L[k].strip(): k -= 1
        if k >= 0 and L[k].strip() == "---": a = k          # 앞 구분선도 함께
        del L[a:e]
        L[a:a] = [""]
        t = find(o["to_before"])
        tag = f'<!-- sw:moved {src} from="{o.get("from", "")}" -->'
        L[t:t] = [tag] + block + ["<!-- /sw:moved -->", "", ""]
        log.append({"src": src, "kind": "move", "anchor": block[0][:80], "from": o.get("from", ""), "to": o.get("to", ""), "why": o.get("why", ""), "confirm": o.get("confirm", False), **({"ask": o["ask"]} if "ask" in o else {})})
    elif o["op"] == "draft":
        text = o.get("text") or open(o["file"] if os.path.isabs(o["file"]) else P(o["file"]), encoding="utf-8").read()
        block = trim(text.strip("\n").split("\n"))
        if "before" in o: t = find(o["before"])
        else:
            t = find(o["after"]) + 1
        L[t:t] = [f"<!-- sw:draft {src} -->"] + block + ["<!-- /sw:draft -->", ""]
        log.append({"src": src, "kind": "draft", "anchor": block[0][:80], "why": o.get("why", ""), "confirm": True, **({"ask": o["ask"]} if "ask" in o else {})})
    else:
        raise SystemExit(f"모르는 op: {o['op']}")

if DRY:
    print(json.dumps({"ok": len(log)}, ensure_ascii=False)); raise SystemExit(0)
t = re.sub(r"\n{4,}", "\n\n\n", "\n".join(L))
open(MP, "w", encoding="utf-8").write(t)
lp = P("report", f"{rid}-struct.json")
old = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else []
json.dump(old + log, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
K = {"split": "나누기", "move": "옮기기", "merge": "합치기", "delete": "삭제", "edit": "수정", "renumber": "번호", "draft": "편집 초안"}
md = [f"# {rid} 편집 ② — 구조 작업과 편집 초안", "", "포털에서 '옮겨 옴'·'편집 초안'으로 표시합니다. ✋는 저자 확인이 필요한 항목입니다.", ""]
for x in old + log:
    md.append(f"- [{K.get(x.get('kind'), x.get('kind'))}] {'✋ ' if x.get('confirm') else ''}{x['src']} — {x.get('why', '')}")
    if x.get("anchor"): md.append(f"  - 위치: `{x['anchor']}`")
    if x.get("from"): md.append(f"  - {x['from']} → {x.get('to', '')}")
    if x.get("ask"): md.append(f"  - 확인: {x['ask']}")
open(P("report", f"{rid}-struct.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
print(json.dumps({"applied": len(log), "log": lp}, ensure_ascii=False))
