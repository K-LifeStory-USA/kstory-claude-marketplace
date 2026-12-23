---
name: sw-print
description: 저자가 종이로 검토할 수 있게 인쇄용 PDF를 만든다. 앞쪽에 검토 목록(번호, □ 선택지, 의견 적을 줄, 본문 쪽수), 뒤에 편집본 전문(옮겨 옴·편집 초안 테두리 상자, 검토 번호 꼬리표)을 담는다. Word 전문도 만든다. "프린트해서 보시게", "인쇄본", "PDF로", "전문 파일", "Word로"라고 할 때, sw-portal-publish 다음에 사용한다.
---

# sw-print — 인쇄본·전문 파일

연세가 있는 저자처럼 화면보다 종이가 편한 경우를 위한 것이다. 포털과 같은 데이터(`round.json`)를 쓰므로 검토 번호가 앱의 항목과 1:1로 맞는다.

## 인쇄용 PDF

클라우드 작업 공간에서 만든다(Chromium·한글 폰트 필요, `docs/runtime.md`).
1. 사용자 컴퓨터에서 `manuscript.md`, `portal/build/round.json`, `portal/build/fig/*.svg`를 가져온다.
2. 만들기(쪽수를 맞추려고 두 번 렌더한다):
   ```
   python3 $SW/print/build_print.py <manuscript.md> <round.json> <fig 폴더> <작업 폴더>
   node $SW/print/render.js <작업 폴더>/print.html <작업 폴더>/pass1.pdf
   python3 $SW/print/pages.py <작업 폴더>/
   node $SW/print/render.js <작업 폴더>/print.html "<원고 제목> - <회차> 편집본 (인쇄용).pdf" <작업 폴더>/pages.json
   ```
3. 확인: 모든 검토 번호의 쪽수가 실제 위치와 맞는지(`pages.json`의 쪽마다 "검토 <번호>"가 있는지) 검사하고, 표지·검토 목록 한 쪽·초안 상자 한 쪽을 이미지로 렌더해 눈으로 본다.
4. 원고 폴더 `export/`에 두고 대화에도 보낸다. 커밋 `sw-export(<회차>): 인쇄용 검토본 PDF`.

### 구성과 규칙

- 표지: 보는 법(상자·꼬리표 예시), 꼭 고르실 것/선택 확인 건수
- 검토 목록 ① 꼭 고르실 것: 기본 정보(I), 질문(Q), 편집 초안(D), 꼭 확인(K), 그림(F) — 앱 버튼과 같은 □ 선택지와 빈 줄
- 검토 목록 ② 선택 확인: 옮긴 곳(M), 1차 답변대로 고친 곳(C) — 전/후
- 본문: 장마다 새 쪽, 12.5pt. 편집 초안은 이중 테두리, 옮겨 온 부분은 굵은 테두리 상자로 감싸고 머리말 「편집 초안 · 검토 D1」, 끝에 「▲ 여기까지 · 검토 D1」. 흑백 인쇄에서도 구분되게 색에 기대지 않는다.
- 번호는 종류별로 본문 순서대로 매긴다(D1이 D2보다 앞쪽).
- 각주는 책 끝 "각주"로 모인다.
- 저자가 표시해 돌려주면 `sw-portal-pull` 3번(종이 검토본)으로 회수한다.

## Word 전문

```
python3 $SW/export_docx.py manuscripts/<id> "manuscripts/<id>/export/<제목> - <회차> 편집본.docx"          # 표시 포함
python3 $SW/export_docx.py manuscripts/<id> "…/<제목> - 최종본.docx" --final                                # 표시 없이
```
옮겨 옴·편집 초안은 【 】 머리말과 【여기까지】로 표시된다. 그림은 `_attachments/*.png`.
