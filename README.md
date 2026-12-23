# kstory-claude-marketplace

KStory 내부용 Claude 플러그인 마켓플레이스.

| 플러그인 | 버전 | 내용 |
|---|---|---|
| [storyweave-editor](plugins/storyweave-editor) | 0.3.0 | 한국어 원고 편집 파이프라인과 저자 검토 회차 |

## 쓰는 법

- Claude Code: `/plugin marketplace add <이 저장소 주소 또는 폴더 경로>` → `/plugin install storyweave-editor@kstory`
- Claude(Cowork): `plugins/storyweave-editor` 폴더를 zip으로 묶어 `.plugin`으로 올리거나, 조직 마켓플레이스로 이 저장소를 연결합니다.
- StoryWeave 앱(`story-weave`): Agent SDK의 `plugins: [{ type: "local", path: ".../plugins/storyweave-editor" }]`로 불러옵니다.

## 규칙

- 플러그인을 고치면 `plugins/<이름>/.claude-plugin/plugin.json`과 `.claude-plugin/marketplace.json`의 버전을 함께 올립니다.
- 지금 운영 중인 포털(Artifact)은 0.2.x를 씁니다. 앱용 변경은 0.3부터 별도 버전으로 올립니다.
