#!/usr/bin/env python3
"""profiles/ JSON 생성기. 규칙 체계 문서(rules/편집규칙-체계)의 내용을 데이터로 고정한다.
규칙을 고칠 때는 이 파일이 아니라 생성된 JSON을 직접 수정해도 된다(이 스크립트는 초기 생성용)."""
import json, os, sys

out = sys.argv[1] if len(sys.argv) > 1 else "profiles"
os.makedirs(f"{out}/schools", exist_ok=True)
os.makedirs(f"{out}/genres", exist_ok=True)
os.makedirs(f"{out}/rules", exist_ok=True)

SCHOOLS = {
    "CLR": ("간결파", ["Zinsser, On Writing Well", "Strunk & White", "Orwell, Politics and the English Language"],
            ["군더더기를 덜어 낸다", "짧고 구체적인 말을 쓴다", "능동태를 기본으로 한다", "진부한 비유를 쓰지 않는다"]),
    "STR": ("구조파", ["Minto, The Pyramid Principle"],
            ["결론을 먼저 말한다", "항목은 중복 없이 빠짐없이 나눈다(MECE)", "도입은 상황→문제→질문(SCQ)"]),
    "COG": ("인지파", ["Pinker, The Sense of Style"],
            ["독자에게 보여 주는 고전적 문체", "구정보에서 신정보로", "지식의 저주를 경계한다", "메타 담론을 줄인다"]),
    "STK": ("각인파", ["Heath, Made to Stick"],
            ["단순·의외·구체·신뢰·감성·스토리", "구체적 비유와 사례로 기억에 남긴다", "핵심 메시지는 의도적으로 반복할 수 있다"]),
    "KOR": ("우리말파", ["이오덕, 우리글 바로 쓰기", "김정선, 내 문장이 그렇게 이상한가요?"],
            ["번역투·일본어투를 걷어 낸다", "적·의·것·들을 줄인다", "입말에 가깝게 쓴다"]),
    "AES": ("문장미학파", ["이태준, 문장강화"], ["정확성 위에 개성과 리듬을 살린다"]),
    "NAR": ("서사파", ["Karr, The Art of Memoir", "Gornick, The Situation and the Story", "King, On Writing"],
            ["장면으로 보여 준다", "사건(Situation) 아래의 의미(Story)를 드러낸다"]),
}
for code, (name, refs, principles) in SCHOOLS.items():
    json.dump({"code": code, "name": name, "references": refs, "principles": principles},
              open(f"{out}/schools/{code}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

GENRES = {
    "policy-nonfiction": {
        "name": "정책 논픽션",
        "weights": {"STR": 3, "COG": 3, "STK": 2, "CLR": 2, "KOR": 2, "NAR": 1, "AES": 1},
        "exceptions": ["용어집 등록 전문어는 KOR 풀어쓰기 예외", "저자 회고 장면은 C01(요지 먼저) 예외"],
        "lineage_nodes": ["claim", "figure", "source", "as_of"],
        "rubric": {
            "핵심 약속": "책 전체의 핵심 주장을 한 문장으로 말할 수 있는가",
            "주장–근거": "주요 주장마다 출처·데이터·사례가 붙어 있는가",
            "정직성": "반론과 한계를 다루는가, 진영 편향을 인지하는가",
            "구조": "진단→역사→분석→처방의 논리가 이어지는가",
            "처방 구체성": "제언이 주체·수단·시점을 갖추었는가",
            "고유성": "저자만 할 수 있는 증언·경험의 비중",
        },
        "risks": ["정치적 균형", "실명 인물·집단 평가"],
        "diagrams": ["인과 구조", "정책 비교표", "추이 차트"],
    },
    "memoir": {
        "name": "회고록",
        "weights": {"NAR": 3, "KOR": 3, "COG": 2, "STK": 2, "CLR": 2, "AES": 2, "STR": 1},
        "exceptions": ["장면 문단은 C01 예외", "Voice Profile 표현은 보호"],
        "lineage_nodes": ["person", "year", "place", "event"],
        "rubric": {
            "핵심 약속": "이 삶에서 무엇을 깨달았는지가 보이는가",
            "장면": "요약이 아니라 장면으로 보여 주는가",
            "정직성": "자기 미화 없이 실패도 쓰는가",
            "구조": "시간 나열을 넘어 주제로 엮이는가",
            "고유성": "이 사람만의 목소리가 들리는가",
        },
        "risks": ["제3자 사생활"],
        "diagrams": ["연표", "가계도", "인물 관계도"],
    },
}
for k, v in GENRES.items():
    json.dump({"id": k, **v}, open(f"{out}/genres/{k}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# 규칙: detect.regex 가 있으면 detect.py 가 기계적으로 탐지, 없으면 LLM 단계(sw-language/humanizer)에서 판단
R = []
def rule(id, name, layer, stage, schools, severity, action, regex=None, scope="sentence", threshold=None, note=None, conflicts=None):
    R.append({k: v for k, v in dict(id=id, name=name, layer=layer, stage=stage, schools=schools,
              severity=severity, action=action, detect={"regex": regex, "scope": scope, "threshold": threshold} if regex else {"llm": True},
              conflicts_with=conflicts or [], note=note).items() if v is not None})

# 문장 (language)
rule("S01", "군더더기 서술", "언어", "language", ["CLR", "KOR"], "S2", "suggest",
     r"기에 이르렀다|에 이르러|라고 할 수 있다|다고 할 수 있다|할 수 있을 것이다|하게 되었다")
rule("S02", "번역투", "언어", "language", ["KOR"], "S2", "suggest",
     r"[을를] 통해|에 있어서?|[을를] 가지고 있|에 의해|로부터의|에서의|으로의|중 하나")
rule("S03", "적·의·것·들 과다 (~것은/~하는 것)", "언어", "language", ["KOR"], "S3", "suggest", r"하는 것은|한 것은|라는 것은")
rule("S04", "불필요한 피동", "언어", "language", ["KOR", "CLR"], "S2", "suggest", r"되어지|보여지|여겨지|불리워|만들어지게", conflicts=["COG"])
rule("S05", "강조 부사 남발", "언어", "language", ["CLR"], "S3", "suggest", r"철저히|결코|매우|말 그대로|극도로|그야말로|실로")
rule("S06", "추상어 → 구체어", "언어", "language", ["CLR", "COG", "STK"], "S3", "comment")
rule("S07", "과도하게 긴 문장", "언어", "language", ["CLR", "COG"], "S2", "suggest", note="120자 이상 + 쉼표 3개 이상")
rule("S08", "주어–서술어 호응", "언어", "language", ["CLR", "COG"], "S1", "suggest")
rule("S09", "상투어·관용 수사", "언어", "language", ["CLR"], "S2", "suggest",
     r"준엄한|골든타임|타산지석|뼈아픈|처절한|위대한 여정|눈부신|운명의 드라마|거대한 드라마|역사적 갈림길|기로에 서|우뚝 서|초석|밑거름|청사진|엄중한|냉혹한|서슬|불을 보듯",
     conflicts=["STK"])
rule("N01", "맞춤법·띄어쓰기", "표기", "language", [], "S1", "autofix_confirm")
rule("N02", "외래어 표기", "표기", "language", [], "S1", "autofix_confirm", r"트랜드|소프트 웨어|컨텐츠|리더쉽|메세지")
rule("N03", "용어 표기 통일", "표기", "language", [], "S2", "autofix_confirm", note="glossary.json 기준")
rule("R02", "근접 표현 반복", "반복", "language", ["CLR"], "S2", "suggest", note="detect.py 근접 반복 탐지")
rule("C03", "메타 담론", "구조", "language", ["COG"], "S3", "suggest", r"이 장에서는|본 파트에서는|살펴보고자 한다|살펴보자|알아보자")
# humanizer
rule("A01", "부정 병렬 '단순한 X가 아니라 Y'", "Humanizer", "humanizer", ["CLR"], "S1", "suggest",
     r"단순(한|히)[^.?!]{0,40}(이|가|을|를)? ?(아니|넘어)|더 이상 단순한|결코 단순한")
rule("A02", "의미 부풀리기 어휘", "Humanizer", "humanizer", ["CLR"], "S1", "suggest",
     r"자리매김|획기적|변곡점|이정표|시사하는 바|분수령|신기원|대전환|문명사적")
rule("A03", "상투 결말", "Humanizer", "humanizer", ["CLR"], "S1", "suggest",
     r"(할|해야 할) 때다|무한한 가능성|골든타임|소망한다|이정표가 되기를")
rule("A04", "의인화된 추상 주어", "Humanizer", "humanizer", ["CLR", "COG"], "S2", "suggest",
     r"(역사|시대|기술|시장|현실|숫자|데이터|지표)(가|이|는|은) [^.]{0,20}(묻|답하|말해|증명|웅변|경고|비명)")
rule("A05", "출처 없는 권위 인용", "Humanizer", "humanizer", ["COG"], "S2", "comment",
     r"전문가들[은이]|연구기관들의|학자들[은이]|많은 이들[은이]|흔히들")
rule("A06", "기계적 3항 나열", "Humanizer", "humanizer", ["CLR"], "S2", "comment")
rule("A07", "동의어 순환", "Humanizer", "humanizer", ["COG"], "S2", "comment")
rule("A08", "문두 접속사 과다", "Humanizer", "humanizer", ["CLR"], "S1", "suggest",
     r"(?:^|[.!?]\s+)(또한|아울러|나아가|더불어|게다가)[ ,]", scope="text", threshold=5)
rule("A09", "메타 진입어", "Humanizer", "humanizer", ["COG"], "S1", "suggest",
     r"(?:^|[.!?]\s+)(이는|이 점에서|이처럼|이러한 점에서) ", scope="text", threshold=3)
rule("A10", "'~인 것이다' 종결", "Humanizer", "humanizer", ["KOR"], "S1", "suggest", r"것이다[.!]")
rule("A11", "같은 종결 연속 / 자동 '~고 있다'", "Humanizer", "humanizer", ["AES"], "S2", "suggest", r"고 있다[.!]")
rule("A12", "-적 누적", "Humanizer", "humanizer", ["KOR"], "S2", "suggest", r"[가-힣]{1,4}적(?:인|으로|이다)?\s", scope="paragraph", threshold=6)
rule("A13", "쉼표 과다", "Humanizer", "humanizer", ["KOR"], "S3", "suggest", note="문장당 쉼표 3개 이상")
rule("A14", "시각 장식 (em dash 등)", "Humanizer", "humanizer", ["CLR"], "S2", "suggest", r"—")
rule("A15", "문단 끝 교훈·과잉 대구", "Humanizer", "humanizer", ["CLR"], "S2", "comment")

json.dump({"version": "0.2", "rules": R}, open(f"{out}/rules/common.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"schools {len(SCHOOLS)}, genres {len(GENRES)}, rules {len(R)}")
