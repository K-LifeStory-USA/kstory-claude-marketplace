---
name: sw-genre-review
description: 장르 기준표(정책 논픽션·회고록)로 원고 완성도를 1·3·5점 앵커로 평가하고, 점수를 올리는 구체적 보완 지점과 저자 질문을 리포트한다. 언어·Humanizer 편집 후에 사용한다.
---

# sw-genre-review — 장르 평가

## 절차

1. 기준표 로드: `profiles/genres/<genre>.json`의 `rubric`.
2. 근거 수집: 원고 구조(헤딩), `report/factcheck.md`, `report/language.md` 코멘트(R01·R03·M01), `report/hygiene.md`, `voice.json`의 증언 위치.
3. 기준마다 점수(1·3·5 앵커, 중간값 허용)와 **원고 속 근거**, **5점으로 가는 길**(구체적 조치 1–2개)을 쓴다. 근거 없는 칭찬·비판 금지.
4. 총평: 점수를 가장 크게 움직일 두 가지.
5. 저자에게 확인할 질문 목록.
6. 필요하면 논증 구조도를 `sw-diagram`으로 만들어 리포트에 삽입.
7. `report/genre-review.md` 저장, 커밋.

앵커: 1 = 독자가 알아차릴 결함 / 3 = 장르 평균 / 5 = 이 장르의 좋은 책 수준.
