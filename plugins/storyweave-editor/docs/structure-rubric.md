# 구조 편집 기준표 (sw-structure)

장 단위로 평가한다. 점수는 1·3·5 앵커 기준(2·4 허용). **점수마다 원고 줄 번호를 근거로 단다.**

| key | 기준 | 근거 학파 | 1점 | 3점 | 5점 |
|---|---|---|---|---|---|
| core | 핵심 메시지 | 각인파·구조파 | 장을 읽고 무엇을 말하려는지 한 문장으로 정리하기 어렵다 | 정리는 되지만 본문에 명시되지 않거나 여러 메시지가 경쟁한다 | 한 문장 핵심이 장 앞부분에 명시되고 끝에서 회수된다 |
| thesis_link | 책 주장 기여 | 구조파 | 책의 핵심 주장과 연결이 보이지 않는다 | 연결은 되지만 독자가 추론해야 한다 | 이 장이 책 주장의 어느 부분을 증명하는지 분명하다 |
| support | 근거 구조 | 구조파(MECE) | 근거가 1개뿐이거나 서로 겹친다 | 근거 3~5개, 일부 겹치거나 빠짐 | 근거가 겹치지 않고 빠짐없이 핵심을 받친다 |
| evidence | 주장–근거 | 논증파 | 주장 대부분이 단언이다 | 주요 주장에 자료가 있으나 출처·논거가 약하다 | 주장마다 자료·출처·논거(왜 그 자료가 주장을 뒷받침하는가)가 있다 |
| counter | 반론·한계 | 논증파 | 반론을 다루지 않는다 | 반론을 언급만 한다 | 가장 강한 반론을 다루고 한계를 인정한다 |
| flow | 장 내부 전개 | 인지파 | 문단 순서를 바꿔도 차이가 없다 | 대체로 흐르지만 반복·비약이 있다 | 상황→문제→질문→답 흐름이 분명하고 문단이 앞 문단을 이어받는다 |
| uniqueness | 고유성 | 서사파·구조 편집 | 다른 책에서도 읽을 수 있는 일반론 | 일부 고유한 관점·사례 | 저자만 쓸 수 있는 증언·관점이 장의 중심이다 |

## 장별 출력 (report/structure/chapters/<id>.json)

```json
{"id": "ch3", "label": "3장 북방정책~세계화",
 "governing_thought": "한 문장 핵심 (원고에 없으면 평가자가 정리하고 stated=false)",
 "stated": {"value": true, "line": 180},
 "supports": [{"point": "근거 1", "evidence": "자료·사례 요약 (L190, 각주 3)", "lines": [190]}],
 "scores": {"core": 3, "thesis_link": 4, "support": 2, "evidence": 2, "counter": 1, "flow": 3, "uniqueness": 2},
 "score_reasons": {"core": "… (L180)", "...": "..."},
 "strength": "한 줄", "weakness": "한 줄", "fix": "가장 효과가 큰 보강 1~2개 (구체적으로)",
 "first_chapter_test": {"hook": "...", "stakes": "...", "question": "...", "verdict": "..."}}
```
`first_chapter_test`는 첫 장에만. 평가는 문체가 아니라 **내용과 구조**에 대해서만 한다.

## 책 단위 (report/structure/book.json)

- `thesis`, `criteria`(위 표 key·name·school), `summary`
- `promises`: 프롤로그·목차·PART 도입의 약속 → `delivered_in`(장 id), `verdict`(이행/부분/미이행/약속에 없던 내용)
- `transitions`: 인접 장 연결 점수(1~5)와 근거 — 앞 장 끝의 질문·여운을 다음 장 첫머리가 받는가
- `weak_ranking`: 장끼리 둘씩 비교해 약한 순서
- `restructure`: 합치기·나누기·옮기기·보강·삭제 제안 (`action`, `target`, `why`, `effect`, `line`)
