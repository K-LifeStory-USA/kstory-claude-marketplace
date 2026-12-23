# 검토 워크플로: 버전과 Diff

## 원칙

사용자는 지적을 하나씩 수락·거절하지 않는다. 시스템이 만든 수정본을 Diff로 보고 **되돌리거나 고쳐 쓰기만** 한다. 판정은 `sw-learn`이 추론한다.

## 커밋 규칙

원고 폴더 `manuscripts/<id>/`는 Git 저장소. 스킬 한 단계 = 커밋 하나.

```
v1  original        원본
v2  sw-hygiene
v3  sw-language
v4  sw-humanizer
v5  user-review     사용자 최종본
```

**단계 커밋 전 필수 점검**: `git status`로 작업 트리를 확인한다. 사용자가 고친 내용이 남아 있으면 단계 실행 *전에* `user-edit: <요약>`으로 먼저 커밋한다. 섞어서 커밋하면 사용자 수정이 시스템 수정으로 기록되어 sw-learn 판정이 틀어진다.

커밋 메시지 형식: `<stage>: <요약> [findings: f-0001..f-0042]`

`_attachments/`의 이미지도 같은 커밋에 포함한다. 이미지는 텍스트 Diff가 안 되므로, 도해를 바꿀 때는 소스 파일(Mermaid/SVG)을 함께 커밋해 변경 내용을 비교한다.

## 3-way 판정

원본(A) · 시스템 수정본(B) · 사용자 최종본(C)을 헌크 단위로 비교.

| 사용자 행동 | 판정 | 학습 신호 |
|---|---|---|
| C = B | 수락 | 규칙 정밀도 ↑ |
| C = A | 거절 | 오탐 → 임계값·예외 조정 |
| C ≠ A, B | 부분 수락 | 사용자 문장 = 규칙의 좋은 예시 |
| 시스템이 안 건드린 곳을 수정 | 미탐 | 신규 규칙 후보 |

- 한 헌크에 finding이 여러 개면 '공동 판정'으로 기록.
- 코멘트·리포트형 지적(구조, 은유, 리니지)은 Diff 대상이 아니므로 `report/`와 본문 주석으로 따로 다룬다.

## 검토 도구

- **검토 Diff 페이지**: `python3 storyweave-editor/scripts/diff_html.py manuscripts/<id>` → `report/review-diff.html`. 문단 단위 나란히 보기, 단어 단위 강조, 단계 탭(전체·언어·Humanizer), 규칙 필터, 수정 이유·코멘트, '검토함' 체크(브라우저에 저장), **편집 기준 탭**(적용 학파·가중치, 규칙 49개의 쉬운 설명과 이 원고의 예, 목소리 보호 원칙, 용어 통일표). 규칙 칩에 마우스를 올리면 설명, 누르면 해당 규칙으로 이동. 의뢰자에게 그대로 보낼 수 있는 단일 파일이다. 수정은 페이지가 아니라 `manuscript.md`에서 한다.

- **내부(수동 모드)**: Obsidian Git 플러그인 또는 VS Code Diff.
- **고객**: 수정본을 Word/한글 '변경 내용 추적' docx로 전달 → 돌아온 파일에서 C 추출 → `sw-learn`.

## 저자 검토 포털

이제부터는 HTML 파일을 따로 보내는 대신 저자 검토 포털(링크 하나)로 검토를 받습니다. 회차 준비·게시·회수(portal_build.py → Artifact → portal_pull.py) 절차는 [portal.md](portal.md)를 따릅니다. portal_pull.py --commit도 위의 user-edit 규칙(커밋 전 git status 확인)을 그대로 따릅니다.
