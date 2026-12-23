#!/usr/bin/env python3
"""sw-intake 보조: 원고 폴더 초기화 + Voice 기준선 측정.

사용: python3 intake.py <source.md> <manuscripts_root> <id> [--genre policy-nonfiction]
- <manuscripts_root>/<id>/ 생성 (manuscript.md, _attachments/, report/, labels/)
- manifest.json 골격, voice.json(기준선 지표), glossary.json(빈 골격) 작성
- 장르 판정, 저자 목표·독자, 용어집, 보호 표현은 SKILL.md 절차에 따라 Claude가 채운다.
"""
import sys, os, json, shutil, datetime
sys.path.insert(0, os.path.dirname(__file__))
from metrics import compute

src, root, mid = sys.argv[1:4]
genre = sys.argv[sys.argv.index("--genre") + 1] if "--genre" in sys.argv else None
d = os.path.join(root, mid)
for sub in ("_attachments", "report", "labels"):
    os.makedirs(os.path.join(d, sub), exist_ok=True)
dst = os.path.join(d, "manuscript.md")
if not os.path.exists(dst):
    shutil.copyfile(src, dst)
text = open(dst, encoding="utf-8").read()

def put(name, obj):
    p = os.path.join(d, name)
    if not os.path.exists(p):
        json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

put("manifest.json", {"id": mid, "source": os.path.basename(src),
                      "registered": datetime.date.today().isoformat(),
                      "genre": genre, "subgenre": None, "audience": None, "author_goal": None,
                      "school_overrides": {}, "pipeline": "full"})
put("voice.json", {"baseline": compute(text), "protected_phrases": [], "signature_expressions": [],
                   "dominant_metaphor": None, "notes": []})
put("glossary.json", {"terms": []})
print(json.dumps({"dir": d, "baseline": compute(text)}, ensure_ascii=False))
