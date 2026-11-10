<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
    <img alt="jigkit — Put your AI in a jig. Same quality, every run." src="assets/banner-light.png" width="640">
  </picture>
</p>

<p align="center"><a href="README.md">English</a> · <b>한국어</b></p>

> **상태: 초기 개발 중.** 아래 명령은 v0.1 계획이며 아직 쓸 수 없습니다.

**지그(jig)** 는 공장에서 작업물을 붙잡아, 누가 만들어도 매번 같은 결과가 나오게 하는 틀입니다. **jigkit** 은 AI 로 만드는 일에 그 틀을 씌우는 Claude Code 플러그인입니다.

- **"끝났다"를 믿을 수 있게.** AI 가 "다 했습니다"라고 말하는 것은 증거가 아닙니다. jigkit 은 실제 검사(테스트·빌드·린트)를 돌리고 **승인 / 거절 / 미검증** 으로 알려 줍니다. 승인은 실행한 검사만 내고, 모델은 막을 수만 있습니다.
- **출시 뒤에도 계속 굴러가게.** 버그 제보·고객 문의·요청은 어디서든 들어옵니다. jigkit 은 하나하나를 분명한 수정 명세 → 검증된 수정 → 답장 초안으로 바꾸고, 무엇을 왜 했는지 한 줄씩 기록합니다.
- **누가 돌려도 같은 품질.** 규칙은 모델이 매번 해석하는 문장이 아니라 스크립트에 있습니다. 동료가, 다른 모델이, 한 달 뒤의 내가 돌려도 같은 결과가 나옵니다.

## 원칙

| | 누가 | 예 |
|---|---|---|
| ① 코드 | 파이썬 스크립트(표준 라이브러리만) | 검사 실행, 약해진 테스트 찾기, 설정 읽기 |
| ② 닫힌 판단 | 빠른 모델이 코드가 만든 후보 중에서 고름 | "이 요청은 어느 기능 건인가?" |
| ③ 열린 판단 | 주 모델 | 수정·명세·답장 작성 |
| ④ 사람 | 나 | 머지·배포·전송·삭제 |

규칙으로 정할 수 있으면 코드로 만듭니다. 모델의 답은 쓰기 전에 코드가 검사합니다. 되돌리기 어려운 일은 사람을 기다립니다.

## v0.1 계획

| 명령 | 하는 일 |
|---|---|
| `/jigkit:setup` | 스택·테스트·빌드·린트 명령·배포 방식을 찾아 `.jigkit/config` 에 저장 — 누가 돌려도 같은 검사 |
| `/jigkit:done` | 지금 변경에 실제 검사를 돌리고, 약해진 테스트를 찾고, 유저 저니를 확인해서 승인 / 거절 / 미검증 으로 알려 줌 |
| `/jigkit:design` | 저니 먼저(단계, 화면, 정보마다 언제 필요한지) 정하고, 단계마다 직접 고른 실제 앱 화면을 레퍼런스로 붙임 — 모든 화면에 레퍼런스가 있는지, 두 제품 이상에서 가져왔는지(한 앱 베끼기 방지) 코드로 검사 |
| `/jigkit:launch` | 사이트를 빌드해 띄운 뒤, 사람·검색엔진·링크 미리보기에 보이는 것을 검사: 페이지 제목과 설명, 공유 이미지, sitemap, robots.txt, 404, 아이콘, 보안 헤더, 개인정보처리방침과 약관. 실제 주소에도 같은 검사 |
| `/jigkit:fix` | 어디서 온 요청이든 붙여 넣기 → 명확도 확인 → 수정 명세 → 수정 → `done` 게이트 → 답장 초안 |
| `/jigkit:doctor` | python3·git·gh 와 설치된 jigkit 이 최신인지 점검 |

### 저니: 화면이 아니라 사용자에서 시작

저니(`journeys/<id>.md`)는 사람이 제품 안에서 걷는 길(상품 보기 → 상세 → 결제 → 주문 완료)과, 그 길에서 필요한 정보마다 **언제** 필요한지(`now`, `cached`, `live`, `later`, `batch`)를 적은 파일입니다. 시점이 구조를 정합니다. `jk journey` 는 스택별로 각 시점에 쓰는 가장 단순한 방식을 보여 줍니다(Next.js 16 이면 `'use cache'`, `<Suspense>`, `after()` 등). `now` 가 아닌 것은 이유를 적어야 합니다.

`done` 은 이것을 코드로 확인합니다. 단계마다 화면이 있는지, 단계마다 퍼널 이벤트 `<저니>.<단계>` 를 남기는지(어디서 이탈하는지 셀 수 있게), 브라우저 테스트가 저니 전체를 걸으며 그 이벤트를 순서대로 보는지. 전체 예제는 [docs/examples/nextjs-shop](docs/examples/nextjs-shop/) 에 있습니다.

그다음 계획(여러 프로젝트 한눈에 보기, 고객 문의 자동 접수, 팀 모드)은 [docs/ROADMAP.md](docs/ROADMAP.md) 에 있습니다.

## 설치

Claude Code 에서:

```
/plugin install jigkit --marketplace kimdonghuyn/jigkit
```

Claude Code 를 다시 시작한 뒤 `/jigkit:doctor` 를 실행합니다.

## 필요한 것

- [Claude Code](https://code.claude.com)
- git, Python 3.9 이상 — `python3`(맥에 기본 설치) 또는 `python`. `pip install` 없음
- 맥·리눅스·Windows 를 CI 에서 검사합니다

## 라이선스

[MIT](LICENSE)
