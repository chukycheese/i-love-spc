#!/usr/bin/env python3
"""SEO/AEO 정적 요소 검사. `python3 tools/seo_check.py` (또는 npm run seo)

검사 항목
  1. index.html <head> — canonical · robots · description · Open Graph · Twitter
  2. JSON-LD — 문법, WebSite/CollectionPage/Dataset 구조, 데이터와 값 일치
  3. og:image — 실제 파일 존재, 1200x630 PNG
  4. public/sitemap.xml — XML 문법, 공개 라우트, lastmod
  5. public/llms.txt — 형식, 링크, 데이터 수치
  6. public/robots.txt — 검색·AI 크롤러 허용, Sitemap 줄
  7. 생성물 동기화 — sitemap.xml/llms.txt 가 build_seo.py 결과와 같은지
  8. 공유 검색 링크 (?q=) — app.js 가 지원하고 SearchAction 과 일치하는지
"""
import json
import pathlib
import re
import struct
import sys
import xml.etree.ElementTree as ET

import build_seo

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
PUBLIC = ROOT / "public"
DATA = json.loads((ROOT / "data" / "spc-data.json").read_text(encoding="utf-8"))
SITE = build_seo.SITE
SITE_HOST = SITE.replace("https://", "")

problems = []
checks = 0


def ok(label: str) -> None:
    global checks
    checks += 1
    print(f"  ok  {label}")


def fail(label: str, detail: str = "") -> None:
    problems.append(f"{label}{': ' + detail if detail else ''}")
    print(f" FAIL {label}{': ' + detail if detail else ''}")


def check(condition: bool, label: str, detail: str = "") -> None:
    ok(label) if condition else fail(label, detail)


def meta_map(html: str) -> dict:
    """<meta property/name> 를 속성 이름 그대로 모은다 (중복은 리스트)."""
    found: dict = {}
    for tag in re.findall(r"<meta\b[^>]*>", html, flags=re.I):
        key = re.search(r'(?:property|name)\s*=\s*"([^"]+)"', tag, flags=re.I)
        value = re.search(r'content\s*=\s*"([^"]*)"', tag, flags=re.I)
        if key and value:
            found.setdefault(key.group(1).lower(), []).append(value.group(1))
    return found


def one(meta: dict, key: str):
    values = meta.get(key.lower())
    if not values:
        return None
    return values[0]


def png_size(path: pathlib.Path):
    raw = path.read_bytes()[:33]
    if raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", raw[16:24])


def embedded_jsonld(html: str):
    blocks = re.findall(
        r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, flags=re.S | re.I
    )
    return blocks


def walk(node):
    """@graph 안팎을 가리지 않고 모든 노드를 훑는다."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def main() -> int:
    print(f"seo_check — {SITE}")
    html = INDEX.read_text(encoding="utf-8")
    head = html.split("</head>")[0]
    meta = meta_map(head)

    print("\n[1] index.html <head>")
    canonicals = re.findall(r'<link[^>]+rel="canonical"[^>]*>', head, flags=re.I)
    check(len(canonicals) == 1, "canonical is declared exactly once", f"count={len(canonicals)}")
    canonical = re.search(r'href="([^"]+)"', canonicals[0]).group(1) if canonicals else ""
    check(canonical == SITE + "/", "canonical points at the home URL", canonical)
    check("ko" in re.search(r'<html[^>]*lang="([^"]*)"', html).group(1), "html lang is Korean")
    title = re.search(r"<title>(.*?)</title>", html, flags=re.S)
    check(bool(title) and len(title.group(1)) >= 20, "title is present and descriptive")
    description = one(meta, "description") or ""
    check(60 <= len(description) <= 160, "meta description is 60-160 chars", f"len={len(description)}")
    robots = one(meta, "robots") or ""
    check("index" in robots and "follow" in robots, "robots meta allows indexing", robots)
    check((one(meta, "viewport") or "").startswith("width=device-width"), "viewport meta present")

    print("\n[2] Open Graph / Twitter")
    check(one(meta, "og:type") == "website", "og:type is website", str(one(meta, "og:type")))
    check(one(meta, "og:url") == canonical, "og:url equals canonical", str(one(meta, "og:url")))
    check(bool(one(meta, "og:title")), "og:title present")
    og_desc = one(meta, "og:description") or ""
    check(20 <= len(og_desc) <= 200, "og:description is 20-200 chars", f"len={len(og_desc)}")
    check(one(meta, "og:site_name") is not None, "og:site_name present")
    check(one(meta, "og:locale") in ("ko_KR", "ko_KR "), "og:locale is ko_KR", str(one(meta, "og:locale")))
    check(one(meta, "og:image:alt") is not None, "og:image:alt present")
    check(one(meta, "twitter:card") == "summary_large_image", "twitter:card is summary_large_image")
    check(one(meta, "twitter:image") is not None, "twitter:image present")

    print("\n[3] og:image 파일")
    og_image = one(meta, "og:image") or ""
    check(og_image.startswith(SITE + "/"), "og:image is absolute on the site host", og_image)
    rel = og_image.replace(SITE + "/", "", 1).split("?")[0]
    asset = PUBLIC / rel
    check(asset.is_file(), "og:image file exists in public/", str(asset.relative_to(ROOT)))
    if asset.is_file():
        size = png_size(asset)
        check(size == (1200, 630), "og:image is a 1200x630 PNG", str(size))
        check(one(meta, "og:image:width") == str(size[0]) if size else False, "og:image:width matches file")
        check(one(meta, "og:image:height") == str(size[1]) if size else False, "og:image:height matches file")
        check(asset.stat().st_size < 400_000, "og:image stays under 400 KB", f"{asset.stat().st_size} B")
    icon = re.search(r'<link[^>]+rel="icon"[^>]*href="([^"]+)"', head)
    check(bool(icon), "favicon link present")
    if icon:
        icon_path = PUBLIC / icon.group(1).lstrip("/")
        check(icon_path.is_file(), "favicon file exists in public/", str(icon_path.relative_to(ROOT)))

    print("\n[4] JSON-LD 구조화 데이터")
    blocks = embedded_jsonld(html)
    check(len(blocks) == 1, "one ld+json block", f"count={len(blocks)}")
    graph = []
    if blocks:
        try:
            payload = json.loads(blocks[0])
            ok("ld+json parses as JSON")
        except json.JSONDecodeError as err:
            payload = {}
            fail("ld+json parses as JSON", str(err))
        check(payload.get("@context") == "https://schema.org", "@context is schema.org")
        graph = payload.get("@graph", [])
        check(isinstance(graph, list) and len(graph) >= 4, "@graph holds the node set")

    nodes = list(walk(graph)) if graph else []
    # @graph 노드 정의(="@type"이 있는 객체)의 @id만 중복 검사한다. @id만 있는 객체는 참조다.
    ids = [node["@id"] for node in nodes if isinstance(node, dict) and "@type" in node and "@id" in node]
    check(len(ids) == len(set(ids)), "node @id values are unique", str(ids))
    by_type: dict = {}
    for node in nodes:
        if isinstance(node, dict) and "@type" in node:
            by_type.setdefault(node["@type"], []).append(node)

    website = (by_type.get("WebSite") or [{}])[0]
    check(website.get("url") == SITE + "/", "WebSite.url is the site root", str(website.get("url")))
    check(website.get("name") == "i ❤️ spc", "WebSite.name matches the site title", str(website.get("name")))
    check(website.get("inLanguage") == "ko-KR", "WebSite.inLanguage is ko-KR")
    action = (website.get("potentialAction") or {})
    target = (action.get("target") or {}).get("urlTemplate", "")
    check(target == SITE + "/?q={search_term_string}", "SearchAction target is the ?q= URL", target)
    check(action.get("query-input") == "required name=search_term_string", "SearchAction query-input declared")

    page = (by_type.get("CollectionPage") or by_type.get("WebPage") or [{}])[0]
    check(page.get("@type") == "CollectionPage", "page node is a CollectionPage", str(page.get("@type")))
    check(page.get("url") == SITE + "/", "page.url is the site root")
    check(page.get("dateModified") == DATA["meta"]["updated"], "page.dateModified equals data.meta.updated")
    check(bool(page.get("mainEntity")), "page.mainEntity links the dataset")

    dataset = (by_type.get("Dataset") or [{}])[0]
    check(bool(dataset), "Dataset node present")
    for field in ("name", "description", "url", "creator", "datePublished", "dateModified",
                  "temporalCoverage", "spatialCoverage", "distribution"):
        check(bool(dataset.get(field)), f"Dataset.{field} present")
    check(dataset.get("dateModified") == DATA["meta"]["updated"], "Dataset.dateModified equals data.meta.updated")
    check(dataset.get("isAccessibleForFree") is True, "Dataset.isAccessibleForFree is true")
    down = ((dataset.get("distribution") or [{}])[0]).get("contentUrl", "")
    check(down == SITE + "/data/spc-data.json", "Dataset.distribution points at spc-data.json", down)
    source_urls = {url for _, url in build_seo._sources(DATA)}
    based_on = dataset.get("isBasedOn") or []
    check(bool(based_on) and set(based_on) <= source_urls, "Dataset.isBasedOn cites real sources in the data")

    measured = {item.get("name"): item.get("value") for item in dataset.get("variableMeasured") or []}
    summary = DATA["summary"]
    expected = {
        "사법 리스크": summary["criminalCases"],
        "산재 사망": summary["fatalities"],
        "계열사": summary["subsidiaries"],
        "브랜드": summary["brands"],
        "오너 일가 지분": summary["ownerStake"],
    }
    check(measured == expected, "Dataset.variableMeasured matches summary numbers", f"{measured}")

    print("\n[5] public/sitemap.xml")
    sitemap_path = PUBLIC / "sitemap.xml"
    check(sitemap_path.is_file(), "sitemap.xml exists")
    locs = []
    if sitemap_path.is_file():
        try:
            tree = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
            ok("sitemap.xml parses as XML")
        except ET.ParseError as err:
            tree = None
            fail("sitemap.xml parses as XML", str(err))
        if tree is not None:
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            check(tree.tag.endswith("urlset"), "root element is urlset")
            for url in tree.findall("sm:url", ns):
                locs.append((url.findtext("sm:loc", "", ns), url.findtext("sm:lastmod", "", ns)))
            check([loc for loc, _ in locs] == [SITE + route for route in build_seo.ROUTES],
                  "sitemap covers every public route", str([loc for loc, _ in locs]))
            check(all(loc.startswith(SITE + "/") for loc, _ in locs), "all locs are absolute site URLs")
            check(all(lastmod == DATA["meta"]["updated"][:10] for _, lastmod in locs),
                  "lastmod matches the data date", str([lastmod for _, lastmod in locs]))

    print("\n[6] public/llms.txt")
    llms_path = PUBLIC / "llms.txt"
    check(llms_path.is_file(), "llms.txt exists")
    if llms_path.is_file():
        llms = llms_path.read_text(encoding="utf-8")
        lines = llms.splitlines()
        check(lines[0].startswith("# "), "starts with an H1 title", lines[0] if lines else "")
        check(any(line.startswith("> ") for line in lines[:8]), "has a blockquote summary")
        check(f"{SITE}/sitemap.xml" in llms, "links the sitemap")
        check(f"{SITE}/data/spc-data.json" in llms, "links the raw JSON")
        for anchor in ("#brands", "#trials", "#incidents", "#podcasts"):
            check(f"{SITE}/{anchor}" in llms, f"links section {anchor}")
        check(f"브랜드 {summary['brands']}개" in llms, "brand count matches data")
        check(f"사법 리스크 {summary['criminalCases']}건" in llms, "case count matches data")
        check(llms.rstrip().endswith("표식입니다."), "ends with the closing note")
        check(len(lines) >= 40, "summary is substantial", f"lines={len(lines)}")

    print("\n[7] public/robots.txt")
    robots_path = PUBLIC / "robots.txt"
    check(robots_path.is_file(), "robots.txt exists in public/")
    if robots_path.is_file():
        robots_txt = robots_path.read_text(encoding="utf-8")
        for agent in ("Yeti", "Googlebot", "GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended"):
            check(f"User-agent: {agent}" in robots_txt, f"allows {agent}")
        check(f"Sitemap: {SITE}/sitemap.xml" in robots_txt, "declares the sitemap URL")
        check("Disallow: /" not in robots_txt, "no blanket Disallow")
        check("User-agent: *" in robots_txt, "has a wildcard group")

    print("\n[8] 생성물 동기화 · 공유 검색 링크")
    check(build_seo.build_sitemap(DATA) == sitemap_path.read_text(encoding="utf-8"),
          "sitemap.xml matches build_seo.py output (not stale)")
    check(build_seo.build_llms(DATA) == llms_path.read_text(encoding="utf-8"),
          "llms.txt matches build_seo.py output (not stale)")
    built = PUBLIC / "index.html"
    check(built.is_file(), "built public/index.html exists")
    if built.is_file():
        built_html = built.read_text(encoding="utf-8")
        check(canonical in built_html and '"@context": "https://schema.org"' in built_html,
              "built page keeps canonical and JSON-LD")
        check(og_image in built_html, "built page keeps og:image")

    print("\n[9] <noscript> 요약 · .hero__receipt 동기화")
    noscript_match = re.search(r"<noscript>(.*?)</noscript>", html, flags=re.S | re.I)
    check(bool(noscript_match), "<noscript> block exists in index.html")
    if noscript_match:
        ns = noscript_match.group(1)
        check('href="llms.txt"' in ns, "<noscript> links to llms.txt")
        check('href="sitemap.xml"' in ns, "<noscript> links to sitemap.xml")
        check('href="data/spc-data.json"' in ns, "<noscript> links to data/spc-data.json")
        check(all(t["short"] in ns for t in DATA["trials"]), "<noscript> summarizes all trials")
        check(all(i["title"] in ns for i in DATA["incidents"]), "<noscript> summarizes all incidents")
        check(all(b["name"] in ns for b in DATA["brands"]), "<noscript> lists all brands")
    check(build_seo.build_noscript(DATA) in html, "<noscript> matches build_seo.py output (not stale)")
    check(build_seo.build_hero_receipt(DATA) in html, ".hero__receipt matches build_seo.py output (not stale)")
    if built.is_file():
        check(build_seo.build_noscript(DATA) in built_html, "built page keeps synced <noscript>")
        check(build_seo.build_hero_receipt(DATA) in built_html, "built page keeps synced .hero__receipt")

    app_js = (ROOT / "js" / "app.js").read_text(encoding="utf-8")
    check("URLSearchParams(location.search)" in app_js and "get('q')" in app_js,
          "app.js honours the ?q= search parameter")
    check(f'content="{SITE_HOST}"' in head or SITE_HOST in head, "site host appears in <head>")

    print(f"\n{checks - len(problems)}/{checks} checks passed")
    if problems:
        print("\nPROBLEMS:")
        for problem in problems:
            print(" -", problem)
        return 1
    print("\nSEO CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
