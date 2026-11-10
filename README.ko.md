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
| `/jigkit:start` | 정문. 이 프로젝트가 어디까지 왔고 다음에 할 일 하나가 무엇인지 명령과 함께 보여 줌. 읽기만 함 |
| `/jigkit:setup` | 스택·테스트·빌드·린트 명령·배포 방식을 찾아 `.jigkit/config` 에 저장 — 누가 돌려도 같은 검사 |
| `/jigkit:done` | 지금 변경에 실제 검사를 돌리고, **바꾸기 전 테스트**를 새 코드에 한 번 더 돌리고, 약해진 테스트를 찾고, 유저 저니를 확인해서 승인 / 거절 / 미검증 으로 알려 줌 |
| `/jigkit:design` | 저니 먼저(단계, 화면, 정보마다 언제 필요한지) 정하고, 단계마다 직접 고른 실제 앱 화면을 레퍼런스로 붙임 — 모든 화면에 레퍼런스가 있는지, 두 제품 이상에서 가져왔는지(한 앱 베끼기 방지) 코드로 검사 |
| `/jigkit:launch` | 사이트를 빌드해 띄운 뒤, 사람·검색엔진·링크 미리보기에 보이는 것을 검사: 페이지 제목과 설명, 공유 이미지, sitemap, robots.txt, 404, 아이콘, 보안 헤더, 개인정보처리방침과 약관. 실제 주소에도 같은 검사. 승인할 때마다 **안 본 것**(화면 모양, 속도, 로그인 뒤)을 함께 말함 |
| `/jigkit:fix` | 어디서 온 요청이든 붙여 넣기 → 명확도 확인 → 수정 명세 → 수정 → `done` 게이트 → 답장 초안 |
| `/jigkit:doctor` | python3·git·gh 와 설치된 jigkit 이 최신인지 점검 |

### 관문은 부탁이 아니라 훅

jigkit 은 Claude Code **Stop 훅**을 함께 설치합니다. 어시스턴트가 답을 끝내려 할 때 마지막 승인 이후 바뀐 것이 있으면 `done` 이 알아서 돕니다. 거절이면 보고서와 함께 턴이 막히므로, "다 했습니다"를 먼저 말하고 나중에 확인하는 일이 생기지 않습니다. `.jigkit/config.json` 이 없는 프로젝트는 건드리지 않고, 한 세션에서 연속으로 막는 횟수는 세 번까지입니다.

### 코드가 고쳐진 건가, 테스트가 고쳐진 건가

패턴은 아는 꼼수(assert 삭제, skip, 기대값 변경)만 잡습니다. 그래서 변경이 테스트 파일을 건드렸으면 `done` 은 테스트를 바꾸기 전 상태로 되돌려 새 코드에 한 번 더 돌립니다. 옛 테스트는 실패하는데 새 테스트는 통과하면, 초록불을 만든 건 테스트 수정입니다. 그러면 사람이 이유를 줄 때까지 막습니다. 대상을 mock 으로 바꾸든, 동어반복을 넣든, 허용 오차를 넓히든, 일찍 return 하든 똑같이 드러납니다.

### 저니: 화면이 아니라 사용자에서 시작

저니(`journeys/<id>.md`)는 사람이 제품 안에서 걷는 길(상품 보기 → 상세 → 결제 → 주문 완료)과, 그 길에서 필요한 정보마다 **언제** 필요한지(`now`, `cached`, `live`, `later`, `batch`)를 적은 파일입니다. 시점이 구조를 정합니다. `jk journey` 는 스택별로 각 시점에 쓰는 가장 단순한 방식을 보여 줍니다(Next.js 16 이면 `'use cache'`, `<Suspense>`, `after()` 등). `now` 가 아닌 것은 이유를 적어야 합니다.

`done` 은 이것을 코드로 확인합니다. 단계마다 화면이 있는지, 단계마다 퍼널 이벤트 `<저니>.<단계>` 를 남기는지(어디서 이탈하는지 셀 수 있게), 브라우저 테스트가 저니 전체를 걸으며 그 이벤트를 순서대로 보는지. 전체 예제는 [docs/examples/nextjs-shop](docs/examples/nextjs-shop/) 에 있습니다.

그다음 계획(여러 프로젝트 한눈에 보기, 고객 문의 자동 접수, 팀 모드)은 [docs/ROADMAP.md](docs/ROADMAP.md) 에 있습니다.

## 설치

Claude Code 에서 두 줄:

```
/plugin marketplace add kimdonghuyn/jigkit
/plugin install jigkit@jigkit
```

Claude Code 를 다시 시작한 뒤 `/jigkit:doctor` 를 실행합니다. 아래 항목을 전부 확인하고, 없는 것은 내 운영체제에서 어떻게 설치하는지 알려 줍니다.

## 필요한 것

- [Claude Code](https://code.claude.com)
- **git** — 맥은 `xcode-select --install`, Windows 는 [git-scm.com](https://git-scm.com)
- **Python 3.9 이상** — 맥에는 이미 있습니다(`python3`). Windows 는 [python.org](https://python.org) 에서 받고 "Add python.exe to PATH" 를 체크. jigkit 은 `pip install` 을 하지 않습니다
- **Node.js 20 이상** — 웹 프로젝트용. [nodejs.org](https://nodejs.org) 의 LTS 설치 파일
- 맥·리눅스·Windows 를 CI 에서 검사합니다

### 이런 걸 설치해 본 적이 없다면

Node.js → git → Python(Windows 만) → Claude Code 순서로 설치합니다. 전부 보통의 설치 프로그램입니다. 네 개가 들어가면 빈 폴더에서 Claude Code 를 열고 위 두 줄을 실행하고, 다시 시작한 뒤 `/jigkit:doctor` 를 돌리면 아직 빠진 것을 알려 줍니다. jigkit 은 묻지 않고 설치하는 일이 없습니다.

## 라이선스

[MIT](LICENSE)
