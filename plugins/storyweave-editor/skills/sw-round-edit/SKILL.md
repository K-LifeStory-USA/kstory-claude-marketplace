---
name: sw-round-edit
description: 저자가 포털에서 고른 결정(회신 리포트)대로 다음 회차 편집본을 만든다. 수치·용어 같은 바로 고칠 것, 옮기기·나누기·합치기, "초안을 써 주세요" 항목의 편집 초안, 각주 재번호, 번호 검사를 하고 옮긴 곳과 초안에 표시를 남긴다. "저자 답변대로 고쳐 줘", "다음 회차 편집", "2차 편집본 만들어 줘"라고 할 때, sw-portal-pull 다음에 사용한다.
---

# sw-round-edit — 회차 편집

저자의 결정만 반영한다. 결정이 없는 곳은 고치지 않고, 편집자 판단이 들어간 곳은 저자 확인 항목(✋)으로 남긴다.
스크립트 위치 `$SW`와 작업 위치는 `docs/runtime.md`.

## 입력

- `report/author-reply-<이전 회차>.md` — 사람이 읽는 회신
- `portal/rounds/<이전 회차>/decisions.json` — 원본 결정
- `portal/overrides.json`(제안 원문), `report/structure.md`, `report/factcheck.md`, `report/lineage.md`

## 절차

0. **작업 트리 확인.** `git status`가 깨끗하지 않으면 사용자 수정이 섞이지 않도록 먼저 `user-edit: <요약>`으로 커밋한다(사용자에게 알리고). Obsidian이 그림 링크를 보관함 경로로 바꿔 놓은 경우(`](10_…/_attachments/…)`)는 `_attachments/…`로 되돌릴지 묻는다.
1. **결정 정리.** 회신을 세 묶음으로 나눈다. 각 항목에 회차 번호와 저자 원문을 붙여 사용자에게 한 화면으로 보여 주고 시작한다.
   - ① 바로 고칠 것: 확인 항목 "이대로 고쳐 주세요"(check ok), 질문 답변 중 표현·용어·삭제 지시
   - ② 구조 작업: 재구성 "이렇게 해 주세요"(prop yes) — 나누기·옮기기·합치기·정리
   - ③ 편집 초안: 재구성 "초안을 써 주세요"(prop draft), "자료를 드릴게요"(mat)의 글
   - "원문 유지"(keep)·"그대로 둘게요"(no)는 건드리지 않는다. "논의 필요"(hold)는 질문으로 다음 회차에 다시 묻는다.
2. **① 바로 고칠 것** — 계획 파일을 쓰고 점검 후 적용한다.
   ```
   python3 $SW/round/edits.py manuscripts/<id> plan-edits.json --dry
   python3 $SW/round/edits.py manuscripts/<id> plan-edits.json
   ```
   - op: `replace`(줄 힌트+찾을 말), `replace_all`(용어 통일), `insert_after`(정의 한 문장 추가 등), `delete_block`(절 삭제)
   - 수치는 사실 확인 리포트의 근거값만 쓴다. 출처가 필요한 새 수치는 각주를 단다:
     `python3 $SW/round/footnotes.py manuscripts/<id>/manuscript.md add --after "앵커 문장" --text "출처"`
   - 개념이 다른 말(예: 지정학·지경학)은 저자가 명시하지 않았으면 바꾸지 않고 질문으로 남긴다.
   - 커밋: `sw-edit(<회차>): 저자 <이전 회차> 결정 반영 — <요약>`
3. **② 구조 작업** — 문장은 바꾸지 않고 위치·제목만 옮긴다.
   ```
   python3 $SW/round/blocks.py manuscripts/<id> plan plan-struct.json --dry
   python3 $SW/round/blocks.py manuscripts/<id> plan plan-struct.json
   ```
   - 장 나누기는 `edits.py`로 제목 줄을 바꾼다(예: `### …: ## 삼각축과…` → `## 제6장. …` + 절 제목). 그 뒤 표·그림 번호를 새 장에 맞춰 바꾸고, 그림 파일 이름과 그림 안 캡션도 바꿔 다시 만든다(`diagram.py`, PNG는 2배로 다시 렌더).
   - 합치기는 겹치는 논지를 한곳으로 모은다. 겹쳐서 뺀 문단은 `delete_block`이나 손으로 빼고 `confirm: true`, `ask`("살리고 싶으시면 되돌릴게요")를 단다. 빠진 문단의 고유 표현은 남는 문단에 살린다.
   - "약속 정리"처럼 본문 보강과 약속 삭제 중 고르는 제안은 작은 쪽(약속 삭제·목차 맞춤)을 하고 `confirm: true`로 다른 선택지를 묻는다.
   - 옮긴 뒤 앞뒤 연결어가 끊기면(예: "실용적 통합을 위해") 최소한으로 고치고 기록한다. "이 동맹은"처럼 지시어가 가리키는 문단과 떨어지지 않게 순서를 맞춘다.
   - 커밋: `sw-edit(<회차>): 구조 작업 — <제안 id 요약>`
4. **③ 편집 초안** — 저자 답변과 원고 안의 근거로만 쓴다.
   - 저자 1인칭 증언은 저자가 말한 사실만 쓴다. 역할·장면·숫자를 지어내지 않고, 더 필요한 것은 `ask`로 묻는다.
   - 표·정책 카드의 규모·일정처럼 저자가 정할 값은 "(규모: 저자 확인)"으로 비워 둔다.
   - 새 수치는 검색으로 확인하고 출처 각주를 단다. 확인하지 못한 수치는 넣지 않는다. 넣은 수치 목록을 사용자에게 보고한다.
   - 문체는 저자 원고에 맞춘다(지배 은유 `voice.json`, "필자" 1인칭, 장 사이 연결 문장).
   - 초안 텍스트를 `drafts/<제안 id>.md`로 쓰고 `blocks.py`의 `draft` op로 넣는다. 본문에서 쓰이지 않던 관련 각주(고아 각주)가 있으면 초안에서 연결한다.
   - 커밋: `sw-edit(<회차>): 편집 초안 N건 (<제안 id>)`
5. **정리와 검사** — 먼저 `sw-format` 스킬로 형식을 점검하고 고친다(기호가 그대로 보이는 곳, 표, 그림 경로). 고친 곳은 편집 기록에 `src: "fmt"`로 남는다.
   ```
   python3 $SW/round/footnotes.py manuscripts/<id>/manuscript.md renumber
   python3 $SW/numbering.py manuscripts/<id>
   ```
   - 각주를 본문 순서대로 다시 매긴다. 고아 각주와 가리키는 대상이 사라진 각주(예: "본문 「…」 도해 참조")는 질문으로 남긴다.
   - 번호 검사 지적이 줄었는지 확인하고 남은 것을 질문 후보로 적는다.
6. **다음 회차 준비** — `portal/overrides-<회차>.json`에 새 질문만 쓴다(`{"questions":[{"id","stage","tag","q","ctx"}]}`). stage는 lin·fact·struct·dia 중 하나. 그다음 `sw-portal-publish`.
7. **보고** — 무엇을 고쳤는지, 저자 확인(✋) 항목, 확인하지 못한 수치를 짧게 알린다. 프로젝트 로그가 있으면 갱신한다.

## 표시 규칙

- 옮긴 덩어리: `<!-- sw:moved <제안 id> from="4장 끝" -->` … `<!-- /sw:moved -->`
- 편집 초안: `<!-- sw:draft <제안 id> -->` … `<!-- /sw:draft -->`
- 표시는 저자가 확인할 때까지 남긴다. 저자가 "이대로 좋아요"를 고르면 다음 회차 편집에서 해당 표시만 지운다. 최종본은 `blocks.py strip`.
