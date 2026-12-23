---
name: sw-structure
description: 원고의 큰 그림을 평가하는 구조 편집(developmental edit). 장마다 핵심 메시지·책 주장 기여·근거 구조·주장–근거·반론·전개·고유성을 기준표로 채점하고, 약속–이행, 장 사이 연결, 약한 장, 재구성 제안(합치기·나누기·옮기기·보강)을 리포트한다. 문장 편집 전에, 리니지·팩트체크 다음에 사용한다.
---

# sw-structure — 구조 편집

스크립트 위치 `$SW`와 작업 위치(사용자 컴퓨터·클라우드)는 `docs/runtime.md`.

문장을 다듬기 전에 "이 장이 있어야 하는가, 제자리에 있는가, 충분한가"를 판단한다. 원고는 고치지 않고 리포트와 제안만 낸다.

## 기준 (docs/structure-rubric.md)

| 기준 | 학파 |
|---|---|
| 핵심 메시지 | 각인파·구조파 |
| 책 주장 기여, 근거 구조(MECE) | 구조파 |
| 주장–근거, 반론·한계 | 논증파 (Toulmin, The Craft of Research) |
| 장 내부 전개, 장 사이 연결 | 인지파 |
| 고유성(증언·관점) | 서사파·구조 편집 실무 |
| 약속–이행 | 구조 편집 실무 |

## 절차

1. **준비**: `python3 $SW/structure.py manuscripts/<id> prepare`
   → `report/structure/` 에 장별 본문(줄 번호), `metrics.json`(분량·각주·수치·증언·반복), `transitions.json`(장 연결부), `promises.md`(프롤로그·목차·PART 도입)
2. **책의 핵심 주장 확정**: 프롤로그·부제·manifest의 저자 목표로 한 문장. 장 평가의 기준점.
3. **장별 평가**: 장을 2~3개씩 묶어 서브에이전트에 맡긴다. 입력은 기준표, 약속 원문, 지표, 장 본문. 출력은 `report/structure/chapters/<id>.json`. 첫 장은 `first_chapter_test`(독자를 끄는가, 왜 중요한지, 책의 질문)를 포함. 점수마다 줄 번호 근거 필수. 3점 = 장르 평균, 부풀리지 않는다.
4. **책 단위 종합** (`report/structure/book.json`)
   - 약속–이행: 프롤로그·목차·PART 도입의 약속을 장에 연결 (이행/부분/미이행/약속에 없던 내용)
   - 장 사이 연결: `transitions.json`으로 인접 장마다 1~5점
   - 약한 장: 점수 평균 + 장끼리 둘씩 비교로 순서
   - 재구성 제안: 합치기·나누기·옮기기·보강·정리 (대상, 이유, 기대 효과, 줄)
5. **렌더링**: `python3 $SW/structure.py manuscripts/<id> render`
   → `report/structure.md`, 성적표 `_attachments/fig-0-2-structure-scorecard.svg`, findings(stage=structure, D01)
6. **커밋**: `sw-structure: 장 평균 x.x, 재구성 제안 N건`. 저자와 재구성 여부를 정한 뒤 sw-language로.

## 주의

- 문체가 아니라 내용·구조만 평가한다.
- 재구성은 저자 결정이다. 시스템은 제안만 한다.
- 지표(분량·각주)는 판단의 출발점일 뿐이다. 짧아도 충분한 장, 길어도 반복인 장이 있다.
