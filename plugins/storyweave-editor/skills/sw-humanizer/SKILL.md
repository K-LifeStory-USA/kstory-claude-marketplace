---
name: sw-humanizer
description: 정형화된 AI 문체 흔적(단순한 X가 아니라 Y, ~것이다 종결, 문두 접속사·메타 진입어 과다, 부풀리기 어휘, em dash 등)을 덜어 내되 저자 목소리는 보호한다. sw-language 다음 단계로 사용하고, 전후 문체 지표를 측정한다.
---

# sw-humanizer — AI 문체 흔적

스크립트 위치 `$SW`와 작업 위치(사용자 컴퓨터·클라우드)는 `docs/runtime.md`.

탐지기 회피가 아니라 상투성 제거가 목적이다. 규칙 A01–A15, 지표 Q01–Q04 (`rules/편집규칙-체계` 6.7).

## 절차

1. **전 지표**: `python3 $SW/metrics.py manuscripts/<id>/manuscript.md --json`, `detect.py --stage humanizer`
2. **edit list**: sw-language 단계에서 만든 `report/edits/chunk-*.json`의 `stage: "humanizer"` 항목을 쓴다. 단독 실행이면 `docs/editing-guide.md`로 humanizer 규칙만 담은 edit list를 새로 만든다.
3. **적용**: `python3 $SW/apply_edits.py manuscripts/<id> --stage humanizer report/edits/chunk-*.json`
4. **후 지표·탐지**: metrics.py, `detect.py --stage humanizer` 결과는 `report/detect-humanizer-after.jsonl`로 보관 → 전후 비교표를 report에 남긴다.
5. **보존 검증**: 숫자 multiset, 각주 표시, 보호 표현, 헤딩·표 행이 편집 전과 같은지 확인.
6. **커밋**: `sw-humanizer: 수정 N건 [findings: u-0001..]`

## 판단 기준

- S1(1회도 결정적) 항상 수정, S2는 3회 이상일 때, S3는 다른 패턴과 겹칠 때만
- 핵심 용어 반복은 유지(문장 연결), 동의어 순환은 줄인다
- Q01(문장 길이 분포)은 AI 신호로 쓰지 않는다 — 리듬 품질 참고용
