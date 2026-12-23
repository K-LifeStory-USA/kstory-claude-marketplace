---
name: sw-intake
description: StoryWeave 원고 편집 파이프라인의 첫 단계. 새 원고를 manuscripts/<id>/ 로 등록하고 장르·독자·저자 목표, 용어집, Voice Profile(보호 표현·지배 은유·문체 기준선)을 정한다. 새 원고를 받았거나 "원고 등록", "편집 시작"이라고 할 때 사용한다.
---

# sw-intake — 원고 등록

스크립트 위치 `$SW`와 작업 위치(사용자 컴퓨터·클라우드)는 `docs/runtime.md`.

무엇을 기준으로 편집할지 정한다. 이후 모든 스킬이 이 파일들을 읽는다.

## 절차

1. **폴더 생성과 기준선 측정**
   ```
   python3 $SW/intake.py <원본.md> manuscripts <id> --genre <policy-nonfiction|memoir>
   ```
   `manuscript.md`, `_attachments/`, `report/`, `labels/`와 `manifest.json`·`voice.json`(지표 기준선)·`glossary.json` 골격이 생긴다.
2. **Git 초기화**: `git init` → `manuscript.md`만 `v1 original`로 커밋.
3. **원고를 읽고 채운다** (프롤로그·목차·장 도입부·저자 1인칭 대목 중심)
   - `manifest.json`: 장르·하위 장르, 독자층, 저자 목표, 학파 가중치 조정(`school_overrides`)과 이유, 추정한 항목은 `assumptions`에 기록
   - `voice.json`: `protected_phrases`(저자 핵심 발언·인용), `signature_expressions`(유지할 고유 표현), `dominant_metaphor`(유지할 은유 프레임과 벗어난 은유 목록), `testimony_sections`(저자 증언 위치)
   - `glossary.json`: 같은 개념의 여러 표기를 찾아 `preferred`/`variants`/`note`. 개념이 다른 단어(예: 지정학·지경학)는 통일하지 말고 note에 저자 확인 표시
4. **커밋**: `sw-intake: manifest·voice·glossary`
5. **사용자에게 확인**: 추정한 저자 목표·독자, 용어 결정이 필요한 항목. 다음 단계는 `sw-hygiene`.

장르·학파 정의는 `profiles/genres/*.json`, `profiles/schools/*.json`.
