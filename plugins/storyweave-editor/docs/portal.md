# 저자 검토 포털 (sw-portal)

저자에게 HTML 파일 여러 개를 보내는 대신, **링크 하나**로 모든 단계의 검토를 받는 방식입니다.
포털은 claude.ai Artifact로 게시하고, 저자의 선택은 Artifact 저장소(db)에 쌓입니다.

## 한 회차의 흐름

```
편집(스킬 실행) → portal_build.py → Artifact 게시(같은 링크 갱신) → 저자 검토·"검토 보내기"
      ↑                                                                      ↓
  다음 회차 편집  ←  git "user-edit:" 커밋 + sw-learn  ←  portal_pull.py  ←  db 결정 내보내기
```

1. **회차 준비** — `portal/state.json`에서 단계 상태와 회차(`round.id`)를 갱신하고, 저자에게 보일 문구는 `portal/overrides.json`(1차) 또는 `portal/overrides-<회차>.json`(2차부터, 새 질문만)에 씁니다. 2차부터는 `round.prev`·`round.edits`·`round.overrides`를 함께 적습니다 (sw-portal-publish).
2. **데이터 생성** — `python3 $SW/portal_build.py manuscripts/<id>`
   → `portal/build/round.json` + `portal/build/fig/*.svg`
3. **게시** — 클라우드 작업 공간에 `index.html`(플러그인 `portal/index.html`)·`round.json`·`fig/*`를 모아 artifacts `publish_files`로 게시합니다(capabilities: `db`). 회차가 바뀌어도 `slug`·`base_version`·`shared_live`를 넣어 **같은 링크에 다시 게시**하고, 옛 그림은 `remove`로 지웁니다.
4. **저자 검토** — 단계 표시줄이 곧 탭입니다. 단계마다 왼쪽(리포트)과 오른쪽(원고·목차 지도·그림·원문 위치)이 바뀝니다. 선택은 즉시 저장되고, "검토 보내기"를 누르면 `rounds/<회차>` 문서가 생깁니다.
5. **회수** — artifacts `db_list`/`db_query`로 `decisions` 컬렉션을 내려받아 실행 (sw-portal-pull):
   `python3 $SW/portal_pull.py manuscripts/<id> <decisions.json> --round r1 --commit`
   - 원고에 바로 반영: 문장 제안의 "원래대로"·"직접 고침", 구조 진단 원문 패널의 문단 수정
   - 리포트로 넘김: `report/author-reply-<회차>.md` (확인 항목, 재구성, 질문 답변, 그림, 메모 의견, 기본 정보)
   - 커밋 전에 `git status`가 깨끗한지 확인합니다 (review-workflow.md의 user-edit 규칙).
6. **다음 회차 편집** — `sw-round-edit`: 바로 고칠 것(`round/edits.py`), 구조 작업·편집 초안(`round/blocks.py`, 표시 주석), 각주(`round/footnotes.py`), 번호 검사. 그다음 1번으로.
7. **인쇄본** — 종이로 검토할 때는 `sw-print`로 검토 목록 + 전문 PDF. 표시해 돌려받으면 sw-portal-pull의 종이 검토본 절차로 회수합니다.
8. **학습** — `learn.py --system <회수 직전 커밋> --user HEAD`로 규칙 점수를 갱신합니다.

## 단계별 화면

| 단계 | 왼쪽 | 오른쪽 | 저자 선택 (db kind) |
|---|---|---|---|
| 원고 접수 | 새 버전 올리기, 책 기본 정보 | 장별 분량 | intake (fields, ok) / uploads |
| 형식 정리 | 자동 반영 요약, 편집자가 마저 정리할 곳 | 정리된 원고 | 없음 |
| 일관성·사실 확인 | 확인 항목 | 원고 속 위치 + 앞뒤 원문 패널 | check: ok / keep / ans(+글) |
| 구조 진단 | 장 점수, 재구성 제안, 질문 | 목차 지도 + 장 원문 편집 패널 | prop: yes / hold / no · q(글) · para(문단 수정) |
| 문장 다듬기 · 자연스러운 문장 | 장 선택, 편집자 메모, 수정 제안 | 원고 (바뀐 부분 / 최종본 / 원래) | change: acc / rej / edit(+글) · note: ok / fix(+글) |
| 도해 | 그림 카드, 질문 | 그림이 들어간 원고 (카드 → 자리로 이동) | fig: ok / re(+글) |
| 최종본 | 단계 상태 | 반영된 원고 | 없음 |

## 저장소 구조 (Artifact db)

- `decisions/<회차>__<항목 id>` — `{round, item, kind, choice, text?, fields?, line?, orig?, sec?, at}`
- `rounds/<회차>` — `{submitted, at, decided, total}`
- `uploads/<시각>_<n>` — 저자가 올린 새 원고(.docx·.md·.txt 텍스트, 12만 자 단위로 나눔)

## 주의

- 포털은 `round.json`을 만든 시점의 원고를 기준으로 합니다. 회수 전에 원고를 고쳤다면 `portal_pull.py`가 찾지 못한 항목을 "반영하지 못한 것"으로 보고합니다.
- 저자는 claude.ai 계정으로 링크를 열어야 합니다. 공유는 Artifact 페이지의 공유 메뉴에서 합니다.

## 2차 이후 화면

| 단계 | 저자에게 보이는 것 | 저자 선택 (db kind) |
|---|---|---|
| 일관성·사실 확인 | 1차 답변대로 고친 곳(전/후), 새 질문 | check2: ok / re(+글) · q |
| 구조 진단 | 편집 초안(꼭 확인), 편집하며 판단한 것(✋), 옮기기·합치기(반영함), 새 질문 | prop: ok / fix(+글) / no · check2: ok / undo / re · q |
| 문장 다듬기 | 1차에서 마무리한 단계 (완료 화면) | 없음 |
| 전체 원고 | 머리 "전체 원고 보기": 처음부터 끝까지, 목차로 이동, 장마다 초안·옮겨 옴 개수 | 없음 |

원고 속 표시: `<!-- sw:moved id from="…" -->`(파란 선, "옮겨 옴") · `<!-- sw:draft id -->`(보라 점선, "편집 초안").
