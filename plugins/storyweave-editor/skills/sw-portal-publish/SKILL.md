---
name: sw-portal-publish
description: 원고와 회차 상태로 저자 검토 포털 데이터를 만들고, 포털을 claude.ai Artifact로 게시하거나 같은 링크에 다시 게시한다. "포털 올려 줘", "저자에게 보낼 링크", "다음 회차 게시", "포털 갱신"이라고 할 때, 편집 단계나 sw-round-edit를 마친 뒤 사용한다.
---

# sw-portal-publish — 포털 게시

저자는 링크 하나로 모든 단계를 검토한다. 회차가 바뀌어도 **같은 링크에 다시 게시**한다. 화면 구성·저장소 구조는 `docs/portal.md`.

## 1. 회차 상태 정하기 (`portal/state.json`)

- `round`: `{"id":"r2","label":"2차","sent":"YYYY-MM-DD"}`. 2차부터 다음을 더한다.
  - `"prev":"r1"` — 지난 결정(`portal/rounds/r1/decisions.json`)을 카드에 "1차 답변"으로 보여 준다.
  - `"edits":["report/r2-edits.json","report/r2-struct.json"]` — 편집 기록으로 "1차 답변대로 고친 곳"·"편집하며 판단한 것" 카드를 만든다.
  - `"overrides":"portal/overrides-r2.json"` — 이번 회차 새 질문.
- `stages[]`: 단계마다 `status`(done·review·work·wait)와 `rounds[]`(`n, scope, when, status, summary`)를 갱신한다. 저자가 이번 회차에 고를 것이 없는 단계는 done으로 둔다(문장 다듬기처럼 마무리된 단계는 완료 화면이 나온다).
- `past_rounds[]`: `{"id":"r1","label":"1차","sent":…, "returned":…, "decisions":62}`

진행률은 "꼭 고르실 것"(기본 정보, 질문, 편집 초안, ✋ 확인, 그림, 1차의 확인·재구성)만 센다. 문장 제안·메모·편집자 수정 확인은 선택 사항이다.

## 2. 데이터 만들기

```
python3 $SW/portal_build.py manuscripts/<id>
```
→ `portal/build/round.json`, `portal/build/fig/*.svg`. 결과의 checks·props·figs 수와 `unplaced`(위치를 못 찾은 문장 제안)를 확인한다. `fig/`에 지난 회차의 옛 그림이 남아 있으면 지운다.

## 3. 게시

게시는 클라우드 작업 공간의 파일로 한다(`docs/runtime.md`).
1. `portal/index.html`(플러그인의 `portal/index.html`), `round.json`, `fig/*.svg`를 사용자 컴퓨터에서 가져와(stage) 클라우드의 게시 폴더 하나에 모은다: `pub/index.html`, `pub/round.json`, `pub/fig/…`
2. 처음이면 artifacts `guide`(topic pages)를 읽고, `describe_capabilities`로 db를 확인한 뒤 `publish_files`로 새 Artifact를 만들고 `declare_capabilities`로 `db`를 선언한다. 제목은 "StoryWeave 저자 검토", 아이콘 Book.
3. 다시 게시할 때는 `get_artifact`로 `version`과 `read` 값을 받고, `list_files`로 기존 파일을 본 뒤 `publish_files`에 `slug`, `base_version`, `shared_live`(read가 users·org·public일 때 그 값)를 넣는다. 바뀐 그림 이름 등 옛 파일은 `remove`로 지운다. 라벨 예: "2차 편집본".
4. 작은 화면 수정은 `edit_version`으로 한다. 플러그인의 `portal/index.html`에도 같은 수정을 반영해 둔다.
5. 링크(slug)는 `portal/state.json`의 `"artifact"`에 적어 둔다.

## 4. 확인과 안내

- 게시 전에 클라우드 브라우저로 `index.html`을 열어 단계별 화면을 확인할 수 있다. 외부 스크립트(htm/preact)는 npm 패키지(`htm@3.1.1`의 `preact/standalone.umd.js`)로 가로채어 띄운다. db가 없으면 "저장되지 않습니다" 띠가 나오는 것이 정상이다.
- 사용자에게: 같은 링크라 저자가 다시 열면 새 회차가 보인다는 것, 공유는 Artifact 페이지의 공유 메뉴에서 저자를 **Contributor**(데이터 쓰기 가능, 페이지 수정 불가)로 넣는다는 것, 저자는 claude.ai 계정으로 열어야 한다는 것을 알린다. 프린트 검토를 원하면 `sw-print`.
- 커밋: `sw-portal(<회차>): 회차 상태·새 질문 — 포털 게시`
