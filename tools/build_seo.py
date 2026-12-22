#!/usr/bin/env python3
"""검색·AI 크롤러용 정적 파일을 데이터에서 만들어 낸다.

- public/sitemap.xml : 공개 라우트 목록 (lastmod = data.meta.updated)
- public/llms.txt    : 사이트 요약·주요 기록·데이터 위치·출처 (llmstxt.org 형식)

원본 데이터는 언제나 data/spc-data.json 하나다. 데이터를 고친 뒤
`python3 tools/build_seo.py` 를 실행하면 사이트맵과 요약이 함께 갱신된다.
"""
import json
import pathlib
import re
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX_HTML = ROOT / "index.html"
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


def _format_dot_date(iso_date: str) -> str:
    parts = iso_date.split("-")
    if len(parts) == 3:
        return f"{int(parts[0])}. {int(parts[1])}. {int(parts[2])}."
    return iso_date


def build_hero_receipt(data: dict) -> str:
    summary = data["summary"]
    union_trial = next((t for t in data["trials"] if t.get("id") == "union"), {})
    hearings = (union_trial.get("progress") or {}).get("hearings")
    hearings_label = f"{hearings}회" if hearings is not None else "-"
    sub_date = _format_dot_date(data["meta"]["asOf"])

    return (
        '<aside class="hero__receipt" aria-hidden="true">\n'
        '      <div class="receipt">\n'
        '        <p class="receipt__brand">SPC GROUP · HAPPY ARCHIVE</p>\n'
        '        <p class="receipt__title">i ❤ spc</p>\n'
        f'        <p class="receipt__sub">기록 영수증 · {escape(sub_date)}</p>\n'
        '        <div class="receipt__rows">\n'
        f'          <p class="receipt__row"><span>소비자 브랜드</span><b>{summary["brands"]}</b></p>\n'
        f'          <p class="receipt__row"><span>핵심 계열사</span><b>{summary["subsidiaries"]}</b></p>\n'
        f'          <p class="receipt__row"><span>오너 일가 지분</span><b>{summary["ownerStake"]}%</b></p>\n'
        f'          <p class="receipt__row"><span>1심 공판</span><b>{escape(hearings_label)}</b></p>\n'
        '          <p class="receipt__row receipt__row--accent"><span>적립 포인트</span><b>0 P</b></p>\n'
        '        </div>\n'
        '        <p class="receipt__barcode"></p>\n'
        '        <p class="receipt__foot">본 영수증은 기록용입니다</p>\n'
        '      </div>\n'
        '    </aside>'
    )


def build_noscript(data: dict) -> str:
    meta = data["meta"]
    summary = data["summary"]
    overwork = data["incidentExtras"]["overwork"]
    trials_li = "\n".join(
        f'        <li>{escape(t["short"])} ({escape(t["charge"])} · {escape(t["court"])} · {escape(t["status"])})</li>'
        for t in data["trials"]
    )
    incidents_li = "\n".join(
        f'        <li>{escape(i["dateLabel"])} [{escape(i["type"])}] {escape(i["title"])}</li>'
        for i in data["incidents"]
    )
    brands_text = ", ".join(escape(b["name"]) for b in data["brands"])

    return (
        "<noscript>\n"
        '  <div class="wrap" style="padding:24px 0">\n'
        '    <section aria-label="아카이브 정적 요약">\n'
        f'      <h2>i ❤ spc — SPC그룹 기록 아카이브 ({escape(meta["asOfLabel"])})</h2>\n'
        f'      <p>핵심 지표: 브랜드 {summary["brands"]}개 · 계열사 {summary["subsidiaries"]}곳 · '
        f'사법 리스크 {summary["criminalCases"]}건 · 산재 사망 {summary["fatalities"]}명 · '
        f'오너 일가 지분 {summary["ownerStake"]}%</p>\n'
        f'      <h3>재판 기록 ({len(data["trials"])}건)</h3>\n'
        "      <ul>\n"
        f"{trials_li}\n"
        "      </ul>\n"
        f'      <h3>중대재해·사건사고 ({len(data["incidents"])}건 · 과로사 {len(overwork["items"])}건 별도)</h3>\n'
        "      <ul>\n"
        f"{incidents_li}\n"
        "      </ul>\n"
        f'      <h3>주요 브랜드 ({len(data["brands"])}개)</h3>\n'
        f"      <p>{brands_text}</p>\n"
        '      <p>원본 데이터 및 크롤러 안내: <a href="data/spc-data.json">data/spc-data.json</a> · '
        '<a href="llms.txt">llms.txt</a> · <a href="sitemap.xml">sitemap.xml</a></p>\n'
        "    </section>\n"
        "  </div>\n"
        "</noscript>"
    )


def sync_index_html(data: dict) -> bool:
    html = INDEX_HTML.read_text(encoding="utf-8")
    receipt_pattern = re.compile(r'<aside class="hero__receipt" aria-hidden="true">.*?</aside>', re.S)
    noscript_pattern = re.compile(r"<noscript>.*?</noscript>", re.S)

    assert receipt_pattern.search(html), "index.html missing .hero__receipt block"
    assert noscript_pattern.search(html), "index.html missing <noscript> block"

    updated = receipt_pattern.sub(lambda _: build_hero_receipt(data), html, count=1)
    updated = noscript_pattern.sub(lambda _: build_noscript(data), updated, count=1)
    if updated != html:
        INDEX_HTML.write_text(updated, encoding="utf-8")
        print("updated", INDEX_HTML.relative_to(ROOT))
        return True
    return False


def main() -> int:
    data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    sync_index_html(data)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for name, body in (("sitemap.xml", build_sitemap(data)), ("llms.txt", build_llms(data))):
        path = PUBLIC / name
        path.write_text(body, encoding="utf-8")
        print("wrote", path.relative_to(ROOT), path.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
