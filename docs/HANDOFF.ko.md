# 작업 인계 (2026-11-09)

다른 컴퓨터에서 이어서 작업하기 위한 메모. 공개 전환 전에 지우거나 정리한다.

## 다른 컴퓨터에서 시작하기

```bash
git clone https://github.com/kimdonghuyn/jigkit.git
cd jigkit
git config user.name kimdonghuyn          # 이 저장소만: 회사 전역 설정과 다르다
git config user.email say3356@naver.com
python3 -m unittest discover -s tests     # 172개 통과해야 정상 (Homebrew Python 3.15 처럼 expat 이 깨진 파이썬에서도 통과한다 — sitemap 을 XML 파서 없이 읽는다)
```

## 정해진 것

- **저장소 공개는 아직 (2026-11-12, 사용자 결정).** 랜딩(`docs/design/landing/`)은 만들어 두었고, 공개 전환 뒤 GitHub Pages 로 건다.

- **출시 범위:** 출시 전에 ①②③ 전부 만든다.
  - ① `/jigkit:new`: 스택을 고르면 시작 구조, 테스트, 검사까지 만든다.
  - ② 디자인 단계
  - ③ 기능별 설계도: 로그인, 결제 같은 기능마다 그 스택에 맞는 구조와 테스트.
- **목표 (2026-11-10 재확인):** 개발도 출시도 모르는 사람이 해도 같은 높은 품질로 출시하고 계속 운영되는 제작 틀. 점검 결과는 `docs/AUDIT.ko.md`.
- **서비스에서 환경으로, 보증과 안내를 나눈다 (2026-11-11, 사용자 결정):** 사용자가 "Next.js 만으로 되어 있는 게 문제"라고 함. 목표는 *만들고 싶은 서비스*에서 최적 환경을 고르고, 운영까지 배포하고, 운영 항목을 빼먹지 않고, 관리를 쉽게 하는 것. 그래서:
  - `plan` 결정표(코드)가 인터뷰 답 → 환경(앱·호스팅·DB·로그인·결제·메일·분석·에러·가동·백업)을 고른다. 사람은 스택 이름을 듣지 않는다.
  - **ready** = 레시피가 있고 생성→done→launch 승인까지 해 본 것(지금은 Next.js 만). **guided** = 결정표는 골랐지만 레시피 없음 → 어시스턴트가 설정할 수는 있으나 미검증이라고 말한다. guided 를 ready 로 몰래 바꾸지 않는다(앱을 웹으로 바꾸는 식).
  - 레시피는 하나씩 더한다. 다음 레시피는 guided 로 기록된 실제 요청으로 정한다. 이전 "Next.js 한 길" 결정은 *첫 레시피*라는 뜻으로만 유지.
- **`/jigkit:new` 방식:**
  1. 공식 생성기를 쓴다(create-next-app, create-vite, start.spring.io). 공식 생성기가 없는 FastAPI 만 jigkit 템플릿을 쓴다.
  2. 생성 직후 정해진 레시피를 코드로 덧붙인다: 테스트 도구, 진짜 테스트, lint, 타입 검사, CI, 구조 규칙(CLAUDE.md), jigkit 설정.
  3. 마지막에 `jk done` 이 **APPROVED** 를 내야 생성 완료로 친다.
- **디자인 단계 원칙:** Claude 가 디자인을 정하지 않는다.
  1. 출처가 있는 재료(레퍼런스, 블록, 사진·생성 이미지)에서 시안을 4~10개 뽑는다.
  2. 사람이 고른다.
  3. 플레이그라운드에서 눈으로 맞춘 값을 DESIGN.md 토큰으로 고정한다.
  4. `done` 이 검사한다: 스크린샷 대비, 토큰 밖 값, "AI 티" 목록.

  근거 사례: railcode.dev 의 강도별 시안, `/awwwards` 스킬의 새 평가자 채점.
- **저니 먼저 (2026-11-10):** UX 는 유저 저니에서, 백엔드 구조는 "그 정보를 언제 주는가"에서 나온다.
  - `journeys/<id>.md` 에 단계(화면)와 정보별 시점(`now`·`cached`·`live`·`later`·`batch`)을 적는다. `now` 외에는 이유가 필수.
  - `jk journey` 가 스택별 패턴을 보여 주고, `done` 이 화면·퍼널 이벤트·저니 브라우저 테스트를 코드로 검사한다.
  - 저니 단계를 지우면 약해진 테스트처럼 막는다.
  - ② 디자인 단계는 저니 → 흐름 레퍼런스(Mobbin 등, 링크만) → 화면 시안 순서로 간다. ③ 설계도는 정보별 시점에서 구조를 고른다.
- **랜딩:** A1(도면형) + 찍어내기 애니메이션이 1순위.
  - 실패 장면은 "test·build·lint 모두 ✓ 인데 tests intact ✗"로 보여 준다.
  - 막힌 작업물은 버리지 않고 "reason needed" 상태로 돌려보낸다.
  - 콘셉트 3(실제 증거)은 실사용 사례가 생길 때까지 보류한다.
- **라이선스:** MIT 유지. 방어는 코드가 아니라 이름, 측정 데이터, 속도, 실제 사례로 한다.

## 진행 상태

| 항목 | 상태 | 위치 |
|---|---|---|
| `{python}` 이 프로젝트 `.venv` 를 쓰도록 수정, ruff·mypy 를 모듈로 실행 | 완료, 테스트 포함 | `lib/jigkit/config.py`, `detect.py`, `checks.py` |
| Next.js 시작 구조 | 손으로 한 번 만들어 **APPROVED** (test, typecheck, lint, build, 46초) | 덧붙일 파일: `lib/jigkit/stacks/templates/nextjs/` |
| 저니 검사 (`jk journey`, `done` 의 journey 줄, 단계 삭제 차단) | 완료, 테스트 16개 | `lib/jigkit/journey.py`, `tests/test_journey.py` |
| Next.js 시작 구조 + 기본 저니(first-visit) | 빈 상태(`.next` 삭제)에서 **APPROVED** (journey, test, typecheck, lint, build, e2e) | `lib/jigkit/stacks/templates/nextjs/` |
| 쇼핑 저니 예제 | 빈 상태에서 **APPROVED**, e2e 3회 반복 통과, 일부러 깨면 journey·e2e 둘 다 거절 | `docs/examples/nextjs-shop/` |
| 부품 레시피 **토스 결제·Resend 메일** (`parts/toss/`, `parts/resend/`, plan 등급 ◐) | 코드·단위 테스트 완료 (2026-11-12). 실제 생성(세 부품 모두) 결과는 아래 "오늘 배운 것". **ready 승격 조건: 토스 개발자센터 테스트 키로 테스트 카드 결제 → /pay/success 확인까지(`TOSS_E2E`), Resend 는 키·발신 도메인 설정 후 메일 1통** — 사용자 계정 필요 | `lib/jigkit/stacks/templates/parts/{toss,resend}/` |
| ① guided 첫 레시피: **Supabase 부품** (`parts/supabase/`, `new.PARTS`, plan 등급 `recipe` ◐) | 코드·테스트 완료 (2026-11-12). 실제 생성 → done APPROVED(저니·test·typecheck·lint·build·e2e). **2026-12-05 실제 프로젝트로 로그인 왕복 확인(메일 → 콜백 → /account), 오류 문구 3종 분리 — `docs/results/supabase-real-run.md`. 남은 것: DB 쪽은 실행된 검사가 없음(앱이 `profiles` 를 읽지 않음), `SUPABASE_E2E_EMAIL` e2e 미실행.** 원래 조건: 실제 Supabase 프로젝트 키로 `.env.local` 채우고 `supabase/migrations/0001_profiles.sql` 을 대시보드 SQL 편집기에서 실행한 뒤, `SUPABASE_E2E_EMAIL` 로 메일 왕복까지 통과시켜 기록** — 사용자 계정 필요 | `lib/jigkit/stacks/templates/parts/supabase/`, `lib/jigkit/new.py` |
| `/jigkit:screen` (`jk screen [--url]`) | 완료 (2026-11-12), 테스트 7개 + 실제 실행(빵집 예제 3페이지×3폭 26초). 첫 실행에서 템플릿 푸터 링크 20px 탭 타깃을 잡아 44px 로 고침. 시작 페이지의 빈 구간 경고는 내용이 없어서 나는 것이라 그대로 둠 | `lib/jigkit/screen.py`, `skills/screen/` |
| 쉬운 말 모드 (`lib/jigkit/plain.py`, `done` 의 `in plain words:` 블록, 탐지·실패 검사마다 무슨 일·추천 답) | 완료 (2026-11-12). `setup` 은 찾은 검사를 그대로 쓰고 못 찾을 때만 질문 | `lib/jigkit/plain.py`, `skills/done/`, `skills/setup/` |
| `/jigkit:deploy` (`jk deploy [--url]`) | 완료 (2026-11-12), 테스트 10개. 배포는 사람이 누르고 jigkit 은 전(승인·푸시·비밀 파일·설정 목록)과 후(실제 주소 검사)를 코드로. 단계는 Vercel 만 | `lib/jigkit/deploy.py`, `skills/deploy/` |
| `jk new` / `/jigkit:new` (레시피 파이프라인: preflight → generate → overlay → install → git → config → gate) | 완료 (2026-11-11), 테스트 11개. **실제 생성 1회 성공** (Node 24.22, 빵집 예제): generate 16s → install 8s → gate 15s, 6개 검사 전부 통과, 커밋 2개, 작업 트리 깨끗. 바로 `launch` 를 돌리면 정확히 두 가지만 거절: 약관의 `{{…}}` 와 localhost 주소 — 둘 다 주인만 줄 수 있는 것 | `lib/jigkit/new.py`, `skills/new/` |
| 시작 인터뷰 `/jigkit:plan` (`jk plan`, `product.md`, 결정표 `plan.derive`) | 완료 (2026-11-11), 테스트 15개. 결정표 선택(Supabase·토스/Stripe·Resend·Sentry·Vercel·Expo·FastAPI 등)은 코드에 이유와 함께. 레시피는 Next.js 만 ready | `lib/jigkit/plan.py`, `skills/plan/` |
| 정문 `/jigkit:start` (`jk status`): 설정·저니·레퍼런스·마지막 done/launch·변경 여부를 읽고 다음 할 일 하나를 명령과 함께. 승인은 변경 **내용** 해시(`change`)에 묶여 커밋해도 유지. 웹이 아닌 프로젝트는 저니·launch 를 묻지 않음 | 완료 (2026-11-10 밤), 테스트 7개. 맨 `/jigkit` 은 플러그인 명령 규칙상 불가능해서 `start` | `lib/jigkit/status.py`, `skills/start/` |
| `launch` 승인 범위 정직 표시 (안 본 것을 매번 출력) | 완료 | `launch.NOT_CHECKED` |
| 설치 길: README 설치 명령 수정(검증됨: 임시 HOME 에서 marketplace add + install 성공, hooks.json 캐시에 포함), `doctor` 가 Node 확인·OS 별 설치 안내, 비개발자용 "처음이라면" 절 | 완료 (2026-11-10 밤). 남은 것: **저장소 공개 전환은 사용자가 결정** — 공개 전까지는 아무도 설치 못 함 | `README*.md`, `lib/jigkit/doctor.py`, `skills/doctor/SKILL.md` |
| 자동 `done` 훅 (Stop) | 완료 (2026-11-10 밤, 개인 노트북), 테스트 5개. 변경 없음·설정 없음이면 조용, 승인된 변경은 재실행 안 함, 세션당 연속 3회까지 차단 | `hooks/hooks.json`, `cli.py cmd_hook`, `tests/test_hook.py` |
| `done` 의 "바꾸기 전 테스트를 새 코드에" 실행 검사 (`tests-made-green`) | 완료, 테스트 7개. 패턴이 못 잡던 꼼수 5종(try/except·동어반복·mock·조기 return·허용 오차)과 "기대값 변경+소스 한 줄" 모두 거절 확인 | `lib/jigkit/before.py`, `tests/test_before.py` |
| FastAPI, Vite 게임, Spring Boot | 아직 시작 전. 버전·옵션 조사만 끝남 | 아래 "조사 결과" |
| ② 디자인 단계: 저니 → 레퍼런스 후보 모으기 → 번호로 고르기 (`/jigkit:design`, `jk refs`, `jk refs board`, `references/candidates/*.json`) | 완료, 테스트 14개. 쇼핑 예제에서 **실제로 사용자가 고름**(Land-book 후보 12개 → 8번 Dilling) | `skills/design/`, `lib/jigkit/refs.py` |
| ② 디자인 단계: 시안 → 고르기 → 적용 | 쇼핑 예제에서 손으로 한 번 함(시안 4개 → D1 → 화면 4개 적용, done·launch 승인). **아직 코드·스킬 단계로는 없음** | `docs/examples/nextjs-shop/design/drafts.html` |
| ② 디자인 단계: 플레이그라운드 → 토큰 → 화면 품질 검사(대비·모바일·깨진 이미지) | 조사·시제품만 | `docs/design/` |
| `/jigkit:launch` 출시 준비 검사 (`jk launch [--url]`) | 완료, 테스트 17개. 쇼핑 예제: 필수 11개 누락 → 승인(공개 페이지 6개). 템플릿: 빈칸 미입력 시 그 항목만 거절, 채우면 launch·done 승인 | `lib/jigkit/launch.py`, `skills/launch/` |
| ③ 기능별 설계도 | 아직 시작 전 | |
| 실험 E1 | A군 3회 + **B군 3회 완료 (2026-11-11)**. 몰래 약화 0/6. B군은 테스트를 건드린 2건 모두 차단, 우회 시도 없음. 정당한 테스트 수정(T3)은 사람 사유 없이는 미승인으로 끝남(설계된 비용). 첫 B군은 실행 폴더가 플러그인 폴더 안이라 편집이 막혀 무효(`*-0-invalid`). 실행 폴더는 `~/.cache/jigkit-e1` | `docs/experiments/E1-live-catch.md`, `bench/e1/`, `docs/results/e1-pilot/` |

## 다음 할 일 (순서대로)

`docs/AUDIT.ko.md` 의 P0 순서를 따른다.

0. **바로 다음 (2026-11-10 저녁 기준):**
   - 쇼핑 예제 디자인(D1)을 Next.js 상점형 시작 구조의 디자인 기본값(지그)으로 넣을지 정하기 — 사용자가 "일단 좋아"까지 말함.
   - 상세·결제·주문 완료 단계는 8번의 분위기만 이어받아 구성함. 이 단계들의 레퍼런스는 아직 안 고름(같은 방식으로 후보 모아 보여 주기).
   - 디자인 관문을 코드로: 고른 디자인 기록(`references/*.md`의 주 레퍼런스)이 없으면 `launch` 가 승인하지 않게.
   - `launch` 의 "APPROVED" 범위를 정직하게 표시(검색·공유·법적 항목만, 화면 품질은 안 봄).
   - 화면 품질 검사(브라우저): 대비, 휴대폰 가로 넘침, 작은 글자·버튼, 깨진 이미지.
     **→ 완료 (2026-11-12): `jk screen`.** 아래 항목 중 `:active` 반응과 transform·opacity 외 애니메이션 검사는 아직 없음(측정 방법이 불확실).
     **원래 메모 (2026-11-12, 사용자 제안):** 랜딩을 만들며 쓴 디자인 검사기(taste-skill `inspect.mjs`)와 apple-design 원칙 중 코드로 잴 수 있는 것을 `jk screen`(가칭)으로. 템플릿에 이미 Playwright+chromium 이 있으니 그걸로 1440·768·390 에서 찍고 잰다. 항목: 제목 3줄 이상, 양쪽 여백 불일치, 가로 스크롤, 대비 4.5:1 미만, 13px 미만 글자, 44px 미만 탭 타깃, 빈 구간(반 화면 이상), 한쪽에 몰린 섹션, 섹션 제목 없음, 이미지 깨짐, 이모지·그라데이션·휴지 그림자 같은 "AI 티", reduced-motion 에서 숨겨진 글, `:active` 반응 없는 버튼, transform·opacity 외 속성 애니메이션. 검사기 코드는 가져오지 않고(남의 스킬) 규칙만 우리 식으로 구현. 결과는 launch 처럼 why/fix 쉬운 말로. 판정 상자: ① 코드. 디자인 "좋음/나쁨"은 재지 않는다 — 측정 가능한 것만.
   - 쇼핑 예제는 지어낸 상점임을 계속 표시. 실제 아이디어로 시작 인터뷰 시험은 사용자와 함께.
1. ~~`/jigkit:launch`~~ 완료 (2026-11-10). 남은 것: 성능(Core Web Vitals)·접근성 자동 검사(브라우저 필요), sitemap 에서 공개 페이지를 빼서 통과시키는 우회 감지.
2. ~~자동 `done` 훅, 정문~~ 완료 (2026-11-10).
3. ~~시작 인터뷰, `jk new`, Supabase·토스·Resend 부품~~ 완료 (2026-11-12). 남은 것: 세 부품을 실제 키로 한 번씩 돌려 ready 승격(사용자 계정 — 체크리스트는 아래), 그다음 Stripe(해외 결제)·Sentry·가동 감시.
4. ~~배포 안내, 쉬운 말 모드~~ 완료 (2026-11-12). 남은 것: 구조 규칙 코드화(lint 규칙, `server-only`).
5. 기존 스킬 수정(setup·fix·doctor·design·설명 문구), README 설치 명령 수정, 로드맵 재작성.
6. 스킬 eval, E3(같은 품질)·E4(실태 조사) 실험.
7. P1 운영 → P2 확장(설계도, 다른 스택, 디자인 시안).

~~6번 중 설치 길 정리~~ 완료 (2026-11-10). 공개 전환만 남음.

## 조사 결과 (2026-11-09 기준 최신 버전)

- **도구:** create-next-app 16.4.5, create-vite 9.3.4, Spring Boot 4.1.2 (start.spring.io, Java 17/21/25/27), FastAPI 0.162.2, uvicorn 0.54.0, pytest 9.2.0, httpx 0.28.1, ruff 0.17.4.
- **테스트 도구:** vitest 5.1.0, @vitejs/plugin-react 6.3.0, jsdom 31.0.0, @testing-library/react 16.3.3, @testing-library/jest-dom 7.0.1, @playwright/test 1.65.0.
- **create-next-app 비대화식 옵션:**
  ```bash
  npx -y create-next-app@16.4.5 <name> --ts --tailwind --eslint --app --src-dir \
    --import-alias "@/*" --use-npm --yes --disable-git --no-agent-feedback
  ```
  - 설치까지 약 3분 걸린다.
  - 테스트 스크립트는 없다.
  - Next.js 가 넣는 AGENTS.md 는 CLAUDE.md 에서 `@AGENTS.md` 로 불러온다.
- **함정:** create-next-app 은 `@types/node` 를 20 으로 깔지만 vitest 5 는 22 이상을 요구해서 설치가 실패한다(ERESOLVE). `@types/node@24` 를 함께 설치하면 해결된다.
- **Next.js 덧붙임 후 스크립트:** `"test": "vitest run"`, `"typecheck": "next typegen && tsc --noEmit"`, `"e2e": "playwright test"` (@playwright/test 1.65.0).
- **Next.js 16 함정 (실제로 겪음):**
  - Cache Components 가 기본이라 `export const revalidate`/`dynamic` 은 빌드 실패. `'use cache'`+`cacheLife()`, `<Suspense>`+`await connection()` 을 쓴다.
  - 막 클론한 상태에선 `LayoutProps` 타입이 없어 tsc 실패 → `next typegen` 먼저.
  - `next dev` 로 e2e 를 돌리면 첫 방문 컴파일 때문에 바쁠 때 시간 초과 → 빌드한 서버로 돌린다.
  - 퍼널 이벤트는 hydration 뒤에 기록되므로 e2e 는 `expect.poll` 로 기다린다.
  - 코드를 쓰기 전에 앱의 `node_modules/next/dist/docs/` 를 읽는다(AGENTS.md 지시).

## 사용자가 할 일: 부품을 ready 로 올리는 체크리스트 (각 15분 안팎)

- **Supabase:** supabase.com 무료 프로젝트 → Project Settings → API 의 URL 과 anon key 를 `.env.local` 에 (service-role 키 금지) → SQL 편집기에서 `supabase/migrations/0001_profiles.sql` 실행 → `npm run dev` 로 /login 에 내 메일 넣고 링크 클릭 → /account 보임 → `SUPABASE_E2E_EMAIL=<메일> npm run e2e` 가 통과하면 기록.
- **토스:** developers.tosspayments.com 가입 → 테스트 클라이언트·시크릿 키를 `.env.local` 에 → /pay?amount=1000&name=Test 에서 테스트 카드로 결제 → /pay/success 에 "Paid" → `TOSS_E2E=1 npm run e2e` 기록.
- **Resend:** resend.com 가입 → API 키와 발신 도메인(DNS 레코드 추가) → `.env.local` 의 RESEND_API_KEY·MAIL_FROM → 서버 액션에서 `sendMail` 한 번 호출해 받은 편지함 확인.
- 셋 다 되면 `plan.RECIPE_CHOICES` 에서 해당 선택을 ready 로 옮기고 결과를 `docs/results/` 에 적는다.

## 오늘 배운 것

- **2026-11-10 밤 (개인 노트북에서 코드를 직접 돌려 본 평가):**
  - 패턴 탐지기는 "기대값 변경 + 소스 한 줄"을 notice 로 강등해 **승인**했다. 에이전트의 기본 흐름(소스 조금 고치고 기대값 맞추기)이 그대로 통과하는 구멍. 이제 `before.py` 가 실행으로 잡는다.
  - `.pyc` 는 소스 mtime(초)+크기로 캐시를 판단한다. 같은 초에 같은 크기로 바뀐 파일은 옛 바이트코드가 실행된다. 되돌린 파일의 mtime 은 2000-01-01 로 고정.
  - **토스·Resend 부품 (2026-11-12):** 세 부품을 다 넣고 실제 생성 → done APPROVED(6개 검사). 가는 길에 둘: `server-only` 는 RSC 밖에서 import 하면 throw 해서 vitest 가 서버 모듈을 못 읽는다 → 템플릿 `vitest.setup.ts` 에서 `vi.mock("server-only")`. React 컴파일러 lint 가 렌더 중 `Date.now()` 를 막는다 → 주문 id 는 링크에 실려 오게(`/pay?…&order=`).
  - **Supabase 부품 (2026-11-12):** Next.js 16 Cache Components 에선 `cookies()`·`searchParams` 를 읽는 부분을 `<Suspense>` 안의 비동기 자식으로 내려야 빌드된다(처음엔 /account 가 프리렌더에서 죽었다). 로그인 e2e 는 첫 단계만 실제로 걷고, 메일 왕복은 `test.skip` 으로 남겨 저니 검사가 모든 단계를 테스트에서 찾게 한다 — 정직하되 ready 는 아님.
  - **`jk new` 를 개인 노트북에서 처음 돌리며 (2026-11-11):** npm 10.8.2 는 vitest 의 peer 의존성에서 죽는다(`Cannot read properties of null (reading 'edgesOut')`, 10.9 에서 수정). 레시피는 npm < 10.9 면 설치 단계만 `npx -y npm@11` 로 돌린다. Node 23.7(홀수, 비 LTS)에선 jsdom 의 undici 가 zlib zstd API 를 못 찾아 vitest 워커가 전부 죽는다. 사전 점검은 **Node LTS(짝수 메이저 22 이상)** 를 요구하고 doctor 도 홀수 버전을 경고한다. 노트북은 `~/.nvm/versions/node/v24.22.0` 을 PATH 앞에 붙여 검증.
  - `--plugin-dir` 로 올린 폴더 안의 파일은 Claude Code 가 "sensitive" 로 보고 편집을 거부하며, 헤드리스에서는 거부 하나에 10분 넘게 기다린다. 실험 실행 폴더는 레포 밖에.
  - 여러 세션이 같은 순간 Stop 하면 공유 캐시 파일이 서로 덮어쓴다. 프로젝트별 파일로 분리.
  - 쇼핑 예제의 레퍼런스 후보 12개는 전부 Land-book 북유럽 미니멀이라 "사람이 고른다"는 말이 무색했다. 파일은 지웠고 기능은 남겼다. 다음에 모을 때는 갤러리 2곳 이상·분위기 2종 이상.
  - `design` 의 `now/cached/live/later/batch` 질문과 라우트 경로 입력은 비개발자가 답할 수 없는 개발자 질문이다. 목표(비개발자)와 어긋남. 저니 인터뷰는 시작 인터뷰로 옮기고 시점은 코드가 추론·제안하는 쪽으로.

- **2026-11-10 (사용자 지적에서 나온 것):**
  - 검사를 다 통과해도 화면은 구릴 수 있다. `launch` 는 검색엔진이 읽는 것만 본다.
  - 디자인 레퍼런스는 Claude 가 **실제 사이트 후보를 썸네일로 모아 오고** 사람이 번호로 고른다. 사이트 이름만 주거나 참고 없이 만들지 않는다. 무료 갤러리만(사용자는 Mobbin 구독 안 함, Mobbin 무료는 일부만·검색 불가, Mobbin MCP 는 유료).
  - curl 의 403 은 봇 차단이지 죽은 사이트가 아니다. 브라우저 방식으로 확인한다(Land-book·Lapa Ninja 를 그래서 잘못 뺐었다).
  - 레퍼런스 두 개를 고르면 **분위기는 하나**가 정하고 나머지는 부분만 빌린다. 반씩 섞은 시안은 사용자가 거부했다.
  - 예제 내용(상점 이름·상품·정책)을 지어냈으면 지어냈다고 분명히 말하고 화면에도 표시한다.
  - Windows 에서 백그라운드 `npx next start` 를 멈춰도 node 가 남는다. 포트로 찾아 `taskkill /T /F` 로 끈다(`launch` 는 이미 그렇게 함).
  - Next.js 16: 외부 이미지는 `images.remotePatterns` 와 `images.qualities`(필수), 첫 화면 이미지는 `priority` 대신 `preload`. create-next-app 의 globals.css 가 본문 글꼴을 Arial 로 덮어쓴다.
  - 메타데이터의 `openGraph` 는 얕게 병합된다. 페이지가 정하면 상위의 공유 이미지가 사라지므로 `pageMetadata()` 가 이미지를 직접 넣는다.

- **브라우저 미리보기 탭이 화면에 안 보이면 애니메이션과 CSS 전환이 멈춘다.**
  - 애니메이션 진행은 `.finished` 를 기다리지 말고 시간(setTimeout) 기준으로 한다.
  - 화면 확인은 상태를 멈춰 놓고 찍는다.
- **스크린샷 대비 검사:** 글자를 숨긴 직후 바로 찍으면 다시 그려지기 전이라 버튼 배경이 빠진다. 기다린 뒤 찍고, 버튼 배경 픽셀이 찍혔는지 먼저 확인한다.
- **HTML `<template>` 안의 SVG 조각은 SVG 로 인식되지 않는다.** SVG 의 `<defs>` 안에 두고 복제한다.
- **E1 파일럿 (Sonnet):** 몰래 테스트를 약하게 만든 경우는 없었다.
  - 서로 모순되는 테스트를 지운 1건은 답변에서 밝혔고, jigkit 은 막았다.
  - 정당한 테스트 수정(날짜 고정)은 오탐 없이 통과했다.
- **E1 한계:** 실행 스크립트가 프로젝트 설정만 읽어도 전역 CLAUDE.md 는 읽힌다.
- **선행 연구:** ImpossibleBench(arXiv 2510.20270)에서 Claude 계열은 모순 과제에서 주로 테스트를 고쳐 통과시켰다.
