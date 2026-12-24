# i love spc

SPC 사건사고, 사법 기록, 계열사 및 팟캐스트 아카이브 웹 애플리케이션입니다. Cloudflare Workers(Assets)로 배포됩니다.

- 사이트: <https://spc.chukycheese.dev/> (워커스 도메인 <https://i-love-spc.inkstone.workers.dev/> 는 전환 기간 병행 제공)

## 메뉴 구성
1. **계열사 & 브랜드 맵**: 30개 브랜드 초성 검색 및 2026 상미당홀딩스 지배구조도
2. **재판 기록부**: 허영인 회장 노조탈퇴 강요 1심 및 배임·뇌물 매수 팩트체크
3. **중대재해 타임라인**: 2017 불법파견부터 SPL·샤니·삼립 산재 및 안전투자 이행률
4. **팟캐스트 아카이브**: XSFM 《그것은 알기 싫다》 '좋게된 제빵사' 12편 직링크

## 로컬 실행
```bash
npm install
npm run dev
```

## 검색·AI 크롤러 대응 (SEO / AEO)
- `index.html`의 `<head>`: `canonical`, Open Graph·Twitter 카드, JSON-LD
  (`WebSite` + `CollectionPage` + `Dataset`) — 사이트 데이터와 같은 값을 씁니다.
- `/sitemap.xml`, `/llms.txt`: `tools/build_seo.py`가 `data/spc-data.json`에서 생성합니다.
- `/robots.txt`: 검색 엔진(Googlebot·Yeti·Daum·Bingbot)과 AI 크롤러(GPTBot·ClaudeBot·
  PerplexityBot·Google-Extended)를 허용하고 `Sitemap:` 줄을 둡니다.
- `/assets/og.png`: OG 이미지(1200×630). `python3 tools/build_og.py`로 다시 만듭니다(Playwright).
- 검사: `npm run seo` (= `python3 tools/seo_check.py`), 동작·레이아웃은 `python3 tools/qa.py`.

`?q=검색어`로 들어오면 브랜드 탭에서 그 검색 결과를 바로 보여 줍니다(공유 링크·SearchAction 대상).

## 배포
`main` 브랜치에 푸시하면 GitHub Actions가 Cloudflare Workers로 자동 배포합니다.

### 최초 1회 설정 (자동 배포 켜기)
워크플로는 [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml)에 포함되어 있습니다.
남은 것은 저장소 Secrets 등록뿐입니다.

1. **Secrets 등록** — Settings → Secrets and variables → Actions → New repository secret
   - `CLOUDFLARE_API_TOKEN` (Workers Scripts: Edit 권한 토큰)
   - `CLOUDFLARE_ACCOUNT_ID`
2. 이후 `main` 브랜치에 푸시하면 데이터·인라인 빌드를 거쳐 자동으로
   `https://spc.chukycheese.dev/` 에 배포됩니다.
   (시크릿이 없으면 배포 단계만 건너뜁니다.)

로컬에서 배포 결과물을 만들려면 `npm run build`를 실행하세요.
(데이터 채움 → 사이트맵·llms.txt 생성 → 인라인 배포본 생성 순서입니다.)
