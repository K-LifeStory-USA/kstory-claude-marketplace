---
name: sw-edit
description: StoryWeave 원고 편집의 안내자. 원고 폴더의 회차 상태·커밋·리포트를 읽고 지금 어디까지 왔는지, 다음에 할 일이 무엇인지 알려 준 뒤 해당 스킬을 이어서 실행한다. "어디까지 했지", "다음 단계 뭐야", "편집 이어서 해 줘", "이 원고 상황 알려 줘"라고 할 때 사용한다.
---

# sw-edit — 진행 안내와 이어 하기

## 1. 상황 파악

원고 폴더 `manuscripts/<id>/`(여럿이면 사용자에게 묻는다)에서 읽는다. 작업 위치는 `docs/runtime.md`.
- `git log --oneline -15`, `git status --short`(사용자 수정이 남아 있는지)
- `portal/state.json`: 회차, 단계 상태, 링크
- `report/`: 어떤 단계 리포트가 있는지, `author-reply-<회차>.md`, `<회차>-edits.md`, `<회차>-struct.md`
- 프로젝트 로그가 있으면 함께 본다.
- `source/`는 접수 당시 원본 보관용이다. 저자가 새로 보낸 수정본으로 보지 않는다. 새 수정본은 `git status`의 `manuscript.md` 변경이나 포털 `uploads`로만 판단한다.

## 2. 지금 위치 → 다음 할 일

| 상태 | 다음 |
|---|---|
| 원고 폴더 없음 | sw-intake |
| intake만 있음 | sw-hygiene → sw-lineage → sw-factcheck → sw-structure → sw-language → sw-humanizer → sw-diagram (`docs/pipeline.md`) |
| 편집 단계 리포트가 있고 포털 미게시 | sw-portal-publish (1차) |
| 포털 게시됨, 회수 전 | 저자 검토 대기. 필요하면 sw-print(인쇄본) |
| 저자가 보냈거나 함께 검토 끝 | sw-portal-pull |
| author-reply 있음, 다음 회차 편집 전 | sw-round-edit |
| 회차 편집 커밋 있음, 게시 전 | sw-portal-publish (같은 링크) → sw-print |
| 모든 단계 done | sw-final-check(새로 쓴 글 마지막 점검, sw-format 포함), 표시 주석 정리(`blocks.py strip`), sw-report, sw-learn, 최종 PDF·Word |

사용자에게는 한두 문장으로: 지금 몇 차, 저자 차례인지 편집자 차례인지, 남은 저자 확인 항목, 다음 할 일. 그리고 이어서 진행할지 묻지 않고, 사용자가 "해 줘"라고 했으면 바로 다음 스킬을 따른다.

## 3. 공통 규칙

- 단계 하나 = 커밋 하나. 커밋 전 `git status` 확인, 사용자 수정은 `user-edit:`로 먼저 커밋. 커밋 이름 `StoryWeave`.
- 저자 결정 밖의 내용 변경은 하지 않는다. 편집자 판단은 저자 확인 항목으로 남긴다.
- 숫자·사실은 출처가 확인된 것만 넣는다.
- 저자에게 보이는 말은 쉬운 한국어로, 줄 번호(L123)나 파일 이름을 쓰지 않는다.
