# 어디서 무엇을 실행하나

StoryWeave는 두 곳에서 일한다.

| 곳 | 무엇이 있나 | 여기서 하는 일 |
|---|---|---|
| **사용자 컴퓨터** (Cowork에 연결한 원고 폴더, 예: `Ghostwriting/`) | `manuscripts/<id>/`(원고 Git 저장소), `storyweave-editor/`(이 플러그인의 원본) | 원고 읽기·고치기, 스크립트 실행, 커밋 — 기본은 여기 |
| **클라우드 작업 공간** | 플러그인 설치본(`${CLAUDE_PLUGIN_ROOT}`), Chromium·Playwright·pandoc·한글 폰트 | Artifact 게시, 인쇄용 PDF 렌더, 화면 확인, 이미지 보기 |

## `$SW` — 스크립트 폴더

스킬 본문의 `$SW`는 아래 중 실행하는 곳의 경로다.
- 사용자 컴퓨터: 원고 폴더 옆의 `storyweave-editor/scripts` (예: `Ghostwriting/storyweave-editor/scripts`)
- 클라우드: `${CLAUDE_PLUGIN_ROOT}/scripts`

사용자 컴퓨터에 `storyweave-editor/`가 없으면 플러그인의 `scripts/`, `profiles/`, `portal/`을 그 폴더로 복사해 둔다(원본 보관). 두 곳의 스크립트가 다르면 사용자 컴퓨터 쪽이 최신이다 — 플러그인을 다시 저장해 맞춘다.

## 옮기는 규칙

- 원고 파일은 사용자 컴퓨터에서 고친다. 클라우드로 가져오는 것은 게시·인쇄·이미지 확인처럼 거기서만 되는 일 때문일 때만.
- 클라우드에서 만든 결과(PDF, PNG, docx)는 원고 폴더(`export/`, `_attachments/`)로 돌려보내고 커밋한다.
- 그림 링크는 원고 기준 상대 경로 `_attachments/…`로 유지한다. Obsidian이 보관함 기준 경로로 바꾸면 되돌린다(스크립트는 두 형식 모두 읽지만, 커밋은 상대 경로로).

## 필요한 것

- 사용자 컴퓨터: python3, git (pandoc·python-docx는 Word 내보내기에만)
- 클라우드: python3, node + playwright(Chromium), pandoc, Noto CJK 폰트, poppler(pdftotext)
