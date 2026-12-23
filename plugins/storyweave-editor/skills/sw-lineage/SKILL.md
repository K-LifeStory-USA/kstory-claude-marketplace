---
name: sw-lineage
description: 원고 안의 수치·주장·인물·연도를 리니지 그래프(claims.json)로 묶고 같은 Claim의 내부 불일치와 출처 누락을 찾는다. sw-hygiene 다음, 문장 편집(sw-language) 전에 사용한다.
---

# sw-lineage — 리니지 그래프

스크립트 위치 `$SW`와 작업 위치(사용자 컴퓨터·클라우드)는 `docs/runtime.md`.

수치·사실을 문장 다듬기 전에 확정하기 위한 단계. 원고를 고치지 않는다.

## 절차

1. **수치 Claim 자동 추출**
   ```
   python3 $SW/lineage.py manuscripts/<id>
   ```
   기본 주제(국가채무비율, 합계출산율, 1인당 GDP, 에너지 수입 의존도, GDP 성장률) 외에 원고 고유 주제가 있으면 `manuscripts/<id>/lineage-topics.json`에 `{"주제": {"kw": "정규식", "unit": "%"}}`로 추가 후 재실행.
2. **LLM 보강** — 스크립트가 못 잡는 것을 `claims.json`의 `nodes`에 `extracted_by: "llm"`으로 추가
   - 비수치 사실(사건 연도, 횟수, 인물·직함, "처음으로", "역대 최저" 같은 최상급 표현)
   - 시계열 모순(설명은 '증가세'인데 값은 감소 등)
   - 노드 형식: `id, topic, claim, lines, status, evidence, source, action`
   - 회고록이면 노드 타입은 인물·연도·장소·사건 (`profiles/genres/memoir.json`)
3. **리포트 검토**: `report/lineage.md`. 불일치(L01)는 저자 확인 대상이며 이 단계에서 고치지 않는다.
4. **커밋**: `sw-lineage: Claim N개, 불일치 M건`
5. 다음: 외부 검증이 필요하면 `sw-factcheck`, 아니면 `sw-language`. 불일치 줄 번호는 language 단계에서 **숫자 잠금** 대상으로 넘긴다.
