# 파이프라인

## 전체 흐름

```mermaid
flowchart LR
  A[sw-intake] --> B[sw-hygiene]
  B --> C[sw-lineage]
  C --> D[sw-factcheck]
  C --> S[sw-structure]
  S --> E[sw-language]
  D --> E
  E --> F[sw-humanizer]
  F --> R{{사용자 Diff 검토}}
  R --> G[sw-learn]
  R --> H[sw-genre-review]
  C --> I[sw-diagram]
  H --> J[sw-report]
  G --> J
```

## 단계별 순서

| # | 스킬 | 목적 | 출력 | 커밋 |
|---|---|---|---|---|
| 1 | sw-intake | 원고를 등록하고 편집 기준(장르·독자·용어·목소리)을 정한다 | manifest, glossary, voice | v1 원본 |
| 2 | sw-hygiene | 내용과 무관한 형식 결함을 먼저 없앤다 | 수정본, findings | ✔ |
| 3 | sw-lineage | 주장·수치·인물·연도를 그래프로 묶고 내부 불일치를 찾는다 | claims.json, 리포트 | — |
| 4 | sw-factcheck | 리니지 노드 중 외부 검증이 필요한 것을 확인한다 | 검증 리포트 | — |
| 4.5 | sw-structure | 장 단위로 핵심 메시지·근거·반론·연결·분량을 평가하고 재구성을 제안한다 (문장 편집 전에) | 구조 리포트, 성적표 | — |
| 5 | sw-language | 학파 프로필에 따라 문장·표기·반복·구조를 다듬는다 | 수정본, findings | ✔ |
| 6 | sw-humanizer | 정형화된 AI 문체 흔적을 덜어 낸다 | 수정본, findings, 지표 | ✔ |
| 7 | (사용자) | Diff를 보고 되돌리거나 고쳐 쓴다 | 최종본 | ✔ |
| 8 | sw-learn | 원본·수정본·최종본을 비교해 판정을 추론하고 규칙 점수를 갱신한다 | decisions, 점수 | — |
| 9 | sw-genre-review | 장르 기준표로 완성도를 평가한다 | 평가 리포트 | — |
| 10 | sw-diagram | 본문 내용으로 도해를 만든다 (선택) | 다이어그램 | ✔ |
| 11 | sw-report | 변화량 중심으로 고객 리포트를 만든다 | report/ | — |

## 순서의 이유

- **큰 구조 → 작은 문장.** 목차·헤딩·각주를 먼저 바로잡아야 이후 단계의 위치 정보(장·문단)가 흔들리지 않는다.
- **구조 편집은 문장 편집 전에.** 잘라 내거나 옮길 문단을 먼저 다듬으면 수고가 버려진다. 재구성 여부를 저자와 정한 뒤 문장 편집으로 간다.
- **리니지는 문장 수정 전에.** 수치·사실을 먼저 확정해야 문장 다듬기가 틀린 내용을 매끄럽게 만드는 일을 피한다.
- **Humanizer는 언어 다음.** 언어 단계의 수정이 새로운 정형 표현을 만들 수 있어 마지막에 한 번 더 거른다.
- **장르 평가는 편집 후에.** 결함이 정리된 원고에서 평가해야 2층 기준(핵심 약속, 고유성)이 제대로 보인다.
- **단계마다 커밋.** 단계별 Diff와 단계 단위 되돌리기가 가능하고, 규칙 겹침이 대부분 분리된다.

## 변형 파이프라인

| 이름 | 순서 | 언제 |
|---|---|---|
| 빠른 정리 | intake → hygiene → humanizer | 초고 상태 점검, 견적용 |
| 사실 검증 | intake → lineage → factcheck | 출간 직전 수치·인용 확인 |
| 전체 편집 | 위 표 1–11 | 일반 편집 의뢰 |
| 재편집 | (사용자 수정본) → language → humanizer → learn | 저자가 고쳐 보낸 원고 |
| 학습만 | learn | 고객 docx가 돌아왔을 때 |

## 평가 루프

- 첫 실행에서 `sw-hygiene --labels`가 편집자 표시를 `labels/editor-marks.jsonl`로 보존 → `eval_golden.py`로 재현율 측정
- 사용자 Diff 검토 커밋 후 `learn.py`로 정밀도(수락률) 측정 → `evals/rule-scores.json` 누적
- 규칙 변경은 `profiles/rules/common.json` 수정 → 골든셋 재평가로 회귀 확인

## 단계 사이 점검

- hygiene 후: 목차↔본문, 각주 번호 일치 확인
- lineage 후: 불일치 항목은 저자 확인 전까지 language에서 해당 문장 수정 보류
- humanizer 후: 변경률 30% 초과 시 의미 보존 재확인, 50% 초과 시 중단
