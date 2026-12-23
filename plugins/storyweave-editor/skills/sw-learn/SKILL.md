---
name: sw-learn
description: 사용자가 Diff로 검토한 최종본을 시스템 수정본과 비교해 각 수정의 수락·부분 수락·거절과 시스템이 놓친 수정을 추론하고 규칙별 점수를 누적한다. 사용자 검토 커밋 후, 또는 고객 docx가 돌아왔을 때 사용한다. 골든셋 평가도 담당한다.
---

# sw-learn — 학습

스크립트 위치 `$SW`와 작업 위치(사용자 컴퓨터·클라우드)는 `docs/runtime.md`.

## A. 사용자 검토 후 (정밀도)

1. 사용자 검토가 커밋되어 있는지 확인 (`user-review: ...`). docx로 돌아왔으면 텍스트를 추출해 `manuscript.md`에 반영 후 커밋.
2. 실행
   ```
   python3 $SW/learn.py manuscripts/<id> --system <시스템 마지막 커밋> --user <사용자 커밋>
   ```
   → `decisions.jsonl`, `report/learn.md`, 플러그인 `evals/rule-scores.json` 누적
3. 해석과 조치
   - 수락률 50% 미만 규칙 → `profiles/rules/common.json`의 정규식·임계값·예외 조정 제안
   - 부분 수락(modified)의 `user_text` → 해당 규칙의 좋은 예시로 `docs/editing-guide.md` 예시 표에 추가 제안
   - 놓침(missed)이 같은 유형 3건 이상 → 신규 규칙 제안
4. 규칙 변경은 사용자 승인 후 반영하고, 골든셋으로 회귀 확인.

## B. 골든셋 평가 (재현율)

```
python3 $SW/eval_golden.py manuscripts/<id>
```
편집자 표시(`labels/editor-marks.jsonl`)를 시스템 수정이 다뤘는지 위치 기준으로 측정 → `report/eval-golden.md`. 놓친 라벨은 유형별로 분석해 규칙 개선 후보를 표로 남긴다.
