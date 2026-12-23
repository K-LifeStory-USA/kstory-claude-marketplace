#!/usr/bin/env python3
"""각주 추가·재번호.

사용
  python3 footnotes.py <manuscript.md> renumber
  python3 footnotes.py <manuscript.md> add --after "앵커 문장" --text "각주 내용"

- 본문에 처음 나오는 순서대로 1부터 다시 매기고, 정의는 문서 끝에 번호 순으로 모은다.
- 본문에서 쓰지 않는 각주: 내용이 비었으면 지우고, 내용이 있으면 끝에 남겨 둔다(어디에 붙일지 저자 확인).
- add: 앵커 문장 바로 뒤에 새 각주를 넣고 재번호한다. 앵커는 원고에 한 번만 있어야 한다.
출력(JSON): 바뀐 번호 대응표, 지운 빈 각주, 남겨 둔 고아 각주.
"""
import re, sys, json

mp, cmd = sys.argv[1], sys.argv[2]
arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
src = open(mp, encoding="utf-8").read()
if cmd == "add":
    anchor, text = arg("--after"), arg("--text")
    n = src.count(anchor)
    if n != 1: raise SystemExit(f"앵커가 {n}곳에 있습니다. 한 곳에만 있는 문장을 주세요.")
    src = src.replace(anchor, anchor + "[^NEW]")
elif cmd != "renumber":
    raise SystemExit(__doc__)

lines = src.split("\n")
DEF = re.compile(r"^\[\^(\w+)\]:\s?(.*)$")
defs, body, i = {}, [], 0
while i < len(lines):
    m = DEF.match(lines[i])
    if m:
        k, v = m.group(1), [m.group(2)]; j = i + 1
        while j < len(lines) and lines[j].strip() and not DEF.match(lines[j]): v.append(lines[j]); j += 1
        defs[k] = "\n".join(v).rstrip(); i = j; continue
    body.append(lines[i]); i += 1
if cmd == "add": defs["NEW"] = text
order = []
for m in re.finditer(r"\[\^(\w+)\]", "\n".join(body)):
    if m.group(1) not in order: order.append(m.group(1))
missing = [k for k in order if k not in defs]
orph = [k for k in defs if k not in order and defs[k].strip()]
dropped = [k for k in defs if k not in order and not defs[k].strip()]
allk = order + orph
mp_ = {o: str(n + 1) for n, o in enumerate(allk)}
b = re.sub(r"\[\^(\w+)\]", lambda m: f"[^{mp_.get(m.group(1), m.group(1))}]", "\n".join(body)).rstrip()
fn = "\n\n".join(f"[^{mp_[k]}]: {defs[k]}" for k in allk if k in defs)
open(mp, "w", encoding="utf-8").write(b + "\n\n" + fn + "\n")
print(json.dumps({"renumbered": {k: v for k, v in mp_.items() if k != v}, "new": mp_.get("NEW"),
                  "dropped_empty": dropped, "orphans_kept": [mp_[k] for k in orph], "missing_definition": missing}, ensure_ascii=False))
