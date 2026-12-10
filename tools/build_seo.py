#!/usr/bin/env python3
"""검색·AI 크롤러용 정적 파일을 데이터에서 만들어 낸다.

- public/sitemap.xml : 공개 라우트 목록 (lastmod = data.meta.updated)
- public/llms.txt    : 사이트 요약·주요 기록·데이터 위치·출처 (llmstxt.org 형식)

원본 데이터는 언제나 data/spc-data.json 하나다. 데이터를 고친 뒤
`python3 tools/build_seo.py` 를 실행하면 사이트맵과 요약이 함께 갱신된다.
"""
import json
import pathlib
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_JSON = ROOT / "data" / "spc-data.json"
PUBLIC = ROOT / "public"
SITE = "https://i-love-spc.inkstone.workers.dev"

# 공개 라우트. 이 사이트는 탭 하나짜리 단일 문서라 라우트는 '/' 하나이고,
# 나머지는 같은 문서의 섹션 앵커다. 앵커는 sitemap에 넣지 않는다.
ROUTES = ("/",)


def _sources(data: dict) -> list:
    seen = []
    for item in list(data["trials"]) + list(data["incidents"]):
        for source in item.get("sources", []):
            publisher, url = source.get("publisher"), source.get("url")
            if url and (publisher, url) not in seen:
                seen.append((publisher, url))
    overwork = data["incidentExtras"]["overwork"].get("source")
    if overwork and (overwork.get("publisher"), overwork.get("url")) not in seen:
        seen.append((overwork.get("publisher"), overwork.get("url")))
    return seen


def build_sitemap(data: dict) -> str:
    lastmod = data["meta"]["updated"][:10]
    urls = "".join(
        "\n  <url>\n"
        f"    <loc>{escape(SITE + route)}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        "  </url>"
        for route in ROUTES
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{urls}\n"
        "</urlset>\n"
    )


def build_llms(data: dict) -> str:
    meta = data["meta"]
    summary = data["summary"]
    overwork = data["incidentExtras"]["overwork"]
    governance = data["governance"]
    podcasts = data["podcasts"]
    owners = ", ".join(
        f'{owner["name"]} {owner["stake"]}%' for owner in governance["owners"]
    )
    publishers = sorted({publisher for publisher, _ in _sources(data) if publisher})

    lines = [
        "# i ❤ spc — SPC그룹 재판·중대재해·계열사 기록 아카이브",
        "",
        "> 달콤한 빵 뒤에 숨겨진 차가운 기록들. SPC그룹의 재판 기록, 중대재해·사건사고",
        f"> 타임라인, 상미당홀딩스 지배구조와 계열사 {summary['subsidiaries']}곳·브랜드 "
        f"{summary['brands']}개를 공개 보도와 법원 판결로",
        "> 정리한 비공식·비영리 팩트체크 사이트입니다. SPC그룹과 무관하며, 공소사실은",
        "> 확정판결 전까지 무죄로 추정됩니다.",
        "",
        f"- 사이트: {SITE}/",
        f"- 사이트맵: {SITE}/sitemap.xml",
        f"- 원본 데이터(JSON): {SITE}/data/spc-data.json",
        f"- 데이터 기준일: {meta['asOf']} (최종 갱신 {meta['updated']})",
        "- 언어: 한국어 (ko-KR)",
        "- 성격: 비공식 · 비영리 기록 정리. 각 항목에 출처 링크 표기",
        "",
        "## 페이지",
        f"- [계열사 & 브랜드 맵]({SITE}/#brands): 소비자 브랜드 {summary['brands']}개, "
        f"핵심 계열사 {summary['subsidiaries']}곳, 상미당홀딩스 지배구조(오너 일가 {summary['ownerStake']}%)",
        f"- [재판 기록부]({SITE}/#trials): 허영인 회장 관련 사법 리스크 {summary['criminalCases']}건 "
        "— 노조 탈퇴 강요 1심(진행 중), 밀다원 배임(무죄 확정), 수사정보 유출(형 확정)",
        f"- [중대재해 타임라인]({SITE}/#incidents): 2017 불법파견부터 "
        f"{len(data['incidents'])}건의 사고 기록, 과로사 {len(overwork['items'])}건, "
        "1,000억 안전투자 이행 점검",
        f"- [팟캐스트 아카이브]({SITE}/#podcasts): XSFM 《{podcasts['show']}》 "
        f"'{podcasts['series']}' {podcasts['count']}편 — 게스트 {podcasts['guest']}",
        "",
        "## 담긴 기록",
        "",
        "### 재판",
    ]
    for trial in data["trials"]:
        lines.append(
            f"- {trial['short']} · {trial['charge']} · {trial['court']} · {trial['status']}"
        )
    lines += ["", "### 중대재해·사건사고"]
    for incident in data["incidents"]:
        lines.append(f"- {incident['date']} · {incident['type']} · {incident['title']}")
    lines += ["", "### 과로사(업무상 질병 사망)"]
    for item in overwork["items"]:
        lines.append(f"- {item['year']} · {item['company']} · {item['cause']} ({item['approval']})")
    fatal = sum(1 for incident in data["incidents"] if incident.get("fatal"))
    lines += [
        f"- 합계: 사고사 {fatal}명 + 과로사 {len(overwork['items'])}명 = "
        f"산재 사망 {summary['fatalities']}명 (2022~2025)",
        "",
        "### 지배구조",
        f"- {governance['holding']['name']}({governance['holding']['en']}), "
        f"{governance['holding']['born']} 출범 — 파리크라상 물적분할로 만들어진 순수지주회사",
        f"- 오너 일가 지분: {owners} (합계 {governance['ownerTotal']}%)",
        "- 주요 자회사: 파리크라상 100%, 삼립 40.66%(유일 상장사), SPL 100%, 섹타나인 100% 등",
        "",
        "### 브랜드",
        "- " + ", ".join(brand["name"] for brand in data["brands"]),
        "",
        "## 데이터",
        f"- [{SITE}/data/spc-data.json]({SITE}/data/spc-data.json): 위 기록의 원본 JSON "
        "(meta·summary·trials·incidents·governance·subsidiaries·brands·podcasts)",
        f"- [{SITE}/sitemap.xml]({SITE}/sitemap.xml)",
        f"- [{SITE}/robots.txt]({SITE}/robots.txt)",
        f"- [{SITE}/assets/og.png]({SITE}/assets/og.png): OG 이미지 (1200×630)",
        "",
        "## 출처",
        "각 기록의 출처는 데이터의 sources 배열과 페이지 카드 안에 링크로 표기되어 있습니다. "
        f"주요 매체: {', '.join(publishers)}.",
        "",
        "## 주의",
        "- SPC그룹 및 그 계열사와 무관한 비공식 기록입니다.",
        "- 공소사실은 확정판결 전까지 무죄로 추정되며, 서술은 표기한 보도와 판결을 요약한 것입니다.",
        "- 브랜드 카드의 색상 이니셜은 공식 로고가 아닌 자체 표식입니다.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for name, body in (("sitemap.xml", build_sitemap(data)), ("llms.txt", build_llms(data))):
        path = PUBLIC / name
        path.write_text(body, encoding="utf-8")
        print("wrote", path.relative_to(ROOT), path.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
