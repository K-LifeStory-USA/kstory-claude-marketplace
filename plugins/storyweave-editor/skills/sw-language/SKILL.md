---
name: sw-language
description: 학파(School of Thought) 프로필에 따라 원고의 맞춤법·띄어쓰기·용어 통일, 군더더기, 번역투, 피동, 상투어, 반복, 긴 문장을 고치고 구조 문제는 코멘트로 남긴다. sw-lineage 다음에 사용하며 수정은 edit list로 만들어 적용한다.
---

# sw-language — 언어

스크립트 위치 `$SW`와 작업 위치(사용자 컴퓨터·클라우드)는 `docs/runtime.md`.

## 절차

1. **1차 탐지**: `python3 $SW/detect.py manuscripts/<id> --stage language` → `report/detect-language.jsonl`
2. **구간 나누기**: 장 단위로 2–3만 자씩. 헤딩·표·목차·참고문헌·부록 표는 제외.
3. **구간별 edit list 작성** (구간이 여러 개면 서브에이전트에 병렬로 맡긴다)
   - 지침: `docs/editing-guide.md` — 같은 패스에서 humanizer 규칙 edit도 함께 만든다(stage로 구분)
   - 입력: manifest·voice·glossary, 탐지 결과, 숫자 잠금 줄(리니지·팩트체크 불일치 줄)
   - 출력: `report/edits/chunk-<X>.json`
   - 검증: `python3 $SW/validate_edits.py manuscript.md report/edits/chunk-<X>.json` → problems 0
4. **의미가 바뀌는 edit 점검**: 고유 개념을 다른 개념으로 바꾼 것(예: 다른 '축'을 '삼각축'으로), 평가적 주장의 강도 변화 → 되돌리거나 고친다.
5. **적용**: `python3 $SW/apply_edits.py manuscripts/<id> --stage language report/edits/chunk-*.json`
   - 각주 표시·보호 표현·숫자가 바뀌는 edit은 자동 거부(N01/N03/N04 표기 예외)
   - 변경률 30% 이상이면 경고, 50% 이상이면 중단하고 사람 검토
6. **커밋**: `sw-language: 수정 N건, 코멘트 M건 [findings: g-0001..]`
7. 다음: `sw-humanizer` (같은 edit list의 humanizer 항목 적용).
