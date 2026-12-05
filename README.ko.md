<div align="center">

<img src="assets/logo.svg" width="96" height="96" alt="Code Atlas Logo" />

# Code Atlas (코드 아틀라스)

**복잡한 코드베이스와 PR(Pull Request)을 단 한 줄의 명령어로 인터랙티브 HTML5 의존성 지도, PR 영향도 레이더, 온보딩 슬라이드 투어, 아키텍처 성적표로 시각화하세요.**

*Google Antigravity 네이티브 기능(`<agent-embed>` Generative UI, 슬라이드 캐러셀, 커스텀 서브에이전트) 완벽 활용 — Claude Code, Cursor, Codex, Gemini CLI 호환*

[![CI & Plugin Spec](https://github.com/gurodino/code-atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/gurodino/code-atlas/actions/workflows/ci.yml)
[![Antigravity Plugin v1](https://img.shields.io/badge/Antigravity-Native_Plugin_v1-38bdf8)](https://antigravity.google/docs/plugins/)
[![Zero Dependencies](https://img.shields.io/badge/Python_3.10+-Zero_Dependencies-34d399)](https://github.com/gurodino/code-atlas)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-818cf8)](./LICENSE)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%9D%A4-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/gurodino)

[**English Documentation**](./README.md) · [**한국어**](./README.ko.md) · [**Pro & 기업용 라이선스**](./COMMERCIAL.md) · [**자매 프로젝트: Skill Forge**](https://github.com/gurodino/skill-forge)

<br />

<img src="assets/hero-preview.svg" width="100%" alt="Code Atlas Preview" />

</div>

---

## 왜 Code Atlas인가요?

기존의 수많은 에이전트 스킬 레포지토리들은 단순한 마크다운 프롬프트 모음집에 불과합니다. **Code Atlas**는 **외부 패키지 설치가 전혀 필요 없는 정적 분석 엔진(`Python` · `TypeScript/JavaScript` · `Go` · `Rust` · `Java/Kotlin`)**과 **Google Antigravity 전용 시각화 기능**을 결합했습니다:

- **실시간 인터랙티브 `<agent-embed>` 그래프:** 채팅/아티팩트 화면 안에서 바로 확대·축소·드래그·심볼 검색이 가능하며, 순환 참조(Tarjan SCC)와 핵심 허브(PageRank)를 즉시 찾아냅니다.
- **역방향 BFS 기반 PR 영향도(Blast Radius) & 보안 게이트:** 내가 수정한 파일 하나가 직접(1-hop)·간접(2+ hop)으로 영향을 주는 모든 하위 모듈과 실행해야 할 테스트 파일을 찾아내고, 실수로 포함된 API 키/시크릿 유출과 AI 환각 패키지(*Slopsquatting*)를 배포 전에 차단합니다.
- **초경량 토큰 설계:** Antigravity의 **20,000 토큰 커스터마이징 예산 중 5% 미만**만 사용하도록 설계되어 다른 MCP·스킬과 함께 써도 절대 퇴출(Eviction)되지 않습니다.

---

## 원클릭 설치 방법

### 방법 A: Google Antigravity 공식 플러그인 설치 *(권장 — 4종 스킬 + `atlas-scout` 서브에이전트 일괄 설치)*

```bash
agy plugin install https://github.com/gurodino/code-atlas
```

### 방법 B: 범용 Agent Skills CLI 설치 *(Antigravity `.agents/skills`, Claude Code, Cursor, Codex 등)*

```bash
npx skills add gurodino/code-atlas
```

---

## 포함된 스킬 & 서브에이전트

| 슬래시 커맨드 | 핵심 기능 | 생성 결과물 |
| :--- | :--- | :--- |
| **`/atlas-map`** | 다국어 코드베이스 의존성 분석, PageRank 핵심 허브, 순환 참조 및 Git 변경 핫스팟 탐지 | 60fps 인터랙티브 HTML5 지식 그래프 (`<agent-embed>`) |
| **`/blast-radius`** | Git 변경사항/PR의 하위 전파 영향도, 누락된 테스트 탐지, 시크릿 유출 및 신규 패키지 검증 | 위험도 게이지 위젯 (`LOW`~`CRITICAL`) & 검증 리포트 |
| **`/code-tour`** | API 라우트·CLI 진입점 자동 탐색 및 실행 흐름 추적 (`file://` 라인 링크 포함) | Mermaid 시퀀스 다이어그램 + Antigravity 슬라이드 캐러셀 |
| **`/arch-health`** | 5대 아키텍처 지표(순환 참조, 500줄 초과 거대 파일, 결합도, 고아 모듈, 테스트 비율) 정밀 진단 | `A+`~`F` 등급 경영진/팀장용 HTML5 아키텍처 성적표 |
| **`atlas-scout`** *(서브에이전트)* | 메인 대화 컨텍스트를 아끼면서 대규모 레포지토리를 백그라운드에서 탐색하는 읽기 전용 스카우트 | 핵심 파일·라인 근거 요약 브리핑 |

---

## 사용 예시

설치 후 **Google Antigravity** 채팅창에 바로 입력해 보세요:

```text
/atlas-map 이 레포지토리의 전체 아키텍처를 인터랙티브 맵으로 그려주고 순환 참조가 있는지 찾아줘
```

```text
/blast-radius 현재 작업 중인 변경사항이 다른 모듈에 미치는 영향도와 위험 점수를 분석해줘
```

```text
/code-tour 요청이 들어와서 처리되기까지의 전체 코드 흐름을 온보딩 슬라이드로 설명해줘
```

```text
/arch-health 우리 프로젝트의 기술 부채 점수를 매기고 가장 먼저 리팩토링할 곳 3곳을 알려줘
```

---

## 후원 및 상용/기업용 라이선스 (Open-Core)

개인 및 단일 레포지토리 로컬 분석 기능은 [**Apache-2.0 라이선스**](./LICENSE) 하에 무료 오픈소스로 제공됩니다([`NOTICE`](./NOTICE) 참조).

- **GitHub PR 자동 코멘트 봇**, **멀티 레포 마이크로서비스 통합 지도**, **기업용 OEM/화이트라벨 라이선스**가 필요하신 경우 [**COMMERCIAL.md**](./COMMERCIAL.md)를 확인해 주세요.
- 이 프로젝트가 유용하셨다면 상단의 **⭐️ Star**와 **❤️ Sponsor** 버튼으로 응원해 주세요!
