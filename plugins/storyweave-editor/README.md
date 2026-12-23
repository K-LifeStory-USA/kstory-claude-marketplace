# StoryWeave Editor

한국어 원고 편집 파이프라인과 저자 검토 회차를 묶은 플러그인. 편집자(James)와 Claude가 원고를 편집하고, 저자는 링크 하나(포털)나 인쇄본으로 검토하고, 그 결정을 다시 편집에 반영하는 흐름을 스킬로 만들었다.

> v0.3.0 (2026-12). 편집 스킬 12개 + 검토 회차 스킬 5개. 샘플 원고 `manuscripts/kyb-economic-route`로 1차 검토(결정 62건)와 2차 편집본·인쇄본까지 진행.

## 한 바퀴

```
sw-intake → sw-hygiene → sw-lineage → sw-factcheck → sw-structure → sw-language → sw-humanizer → sw-diagram
                                                                                                    │
         ┌──────────────────────────────────────────────────────────────────────────────────────────┘
         ▼
  sw-portal-publish ──▶ 저자 검토 (포털 링크 / sw-print 인쇄본) ──▶ sw-portal-pull ──▶ sw-round-edit ─┐
         ▲                                                                                       │
         └──────────────────────────────── 다음 회차 ◀────────────────────────────────────────────┘
  끝나면: 표시 정리 → sw-report · sw-learn · 최종 PDF/Word
```

어디까지 왔는지 모르겠으면 **sw-edit**: 상태를 읽고 다음 스킬로 이어 준다.

## 스킬

| 스킬 | 하는 일 |
|---|---|
| sw-edit | 진행 상황 파악, 다음 할 일 안내·이어 하기 |
| sw-intake | 원고 등록, 장르·독자·목표, 용어집, 목소리 기준선 |
| sw-hygiene | 목차·헤딩·각주·표·마크업·번호 순서 점검과 자동 수정 |
| **sw-format** | 편집 중 형식 점검·수정: 굵게·기울임 짝, 그림 경로, 표 모양, 편집 표시, 남은 태그 |
| **sw-final-check** | 마무리 직전 점검: 새로 쓴 글·옮긴 자리·저자가 고친 곳만 다시 보고, 분명한 것만 기록과 함께 바로잡음 |
| sw-lineage | 수치·주장 그래프, 원고 안의 불일치 |
| sw-factcheck | 외부 자료와 대조 |
| sw-structure | 장 단위 구조 진단, 재구성 제안, 성적표 |
| sw-language | 학파 프로필 기반 문장·표기·반복 편집 |
| sw-humanizer | AI 문체 흔적 덜기 |
| sw-diagram | 본문 근거 도해(SVG·PNG) |
| sw-genre-review | 장르 기준표 평가 |
| sw-report | 고객 리포트 |
| sw-learn | 결정·Diff로 규칙 점수 갱신, 골든셋 평가 |
| **sw-portal-publish** | 회차 상태 → 포털 데이터 → 같은 링크에 게시 |
| **sw-portal-pull** | 저자 결정 회수(앱 또는 종이 표시) → 원고 반영, 회신 리포트, user-edit 커밋 |
| **sw-round-edit** | 저자 결정대로 다음 회차 편집: 바로 고칠 것, 구조 작업, 편집 초안, 각주·번호 정리 |
| **sw-print** | 인쇄용 PDF(검토 목록 + 전문, 테두리 상자·쪽수 연결), Word 전문 |

## 폴더

```
storyweave-editor/
├─ .claude-plugin/plugin.json
├─ skills/            스킬 17개 (SKILL.md)
├─ scripts/           파이프라인 스크립트
│  ├─ round/          회차 편집: edits.py, blocks.py, footnotes.py
│  ├─ print/          인쇄본: build_print.py, print.css, render.js, pages.py
│  ├─ portal_build.py, portal_pull.py, export_docx.py, numbering.py, structure.py, diagram.py …
├─ portal/index.html  저자 검토 포털 페이지 (Preact+htm, Artifact db)
├─ profiles/          학파·장르·규칙·참고 데이터 (JSON)
└─ docs/              pipeline, portal, review-workflow, runtime, editing-guide, structure-rubric, skills

manuscripts/<id>/     원고별 Git 저장소
├─ manuscript.md, _attachments/, manifest·glossary·voice·claims.json, findings.jsonl
├─ portal/            state.json, overrides(-rN).json, rounds/<회차>/, build/
├─ report/            단계 리포트, author-reply-<회차>.md, <회차>-edits / -struct
└─ export/            인쇄용 PDF, Word
```

## 문서

| 문서 | 내용 |
|---|---|
| [docs/pipeline.md](docs/pipeline.md) | 편집 단계 순서와 이유, 변형 |
| [docs/portal.md](docs/portal.md) | 포털 화면, 회차 흐름, 저장소 구조 |
| [docs/review-workflow.md](docs/review-workflow.md) | 커밋 규칙, user-edit, 3-way 학습 |
| [docs/runtime.md](docs/runtime.md) | 사용자 컴퓨터와 클라우드, `$SW` |
| [docs/editing-guide.md](docs/editing-guide.md) | 문장 편집 지침, edit list 형식 |
| [docs/structure-rubric.md](docs/structure-rubric.md) | 구조 진단 기준표 |
| [docs/skills.md](docs/skills.md) | 스킬별 입출력 |

## 원칙

- 단계 하나 = 커밋 하나. 사용자 수정은 먼저 `user-edit:`로 커밋.
- 저자 결정 밖의 내용은 바꾸지 않는다. 편집자 판단은 저자 확인(✋) 항목으로 남긴다.
- 숫자·사실은 출처가 확인된 것만. 저자 증언은 저자가 말한 것만.
- 옮긴 곳·편집 초안은 표시 주석으로 남겨 저자가 확인할 때까지 구분한다.
