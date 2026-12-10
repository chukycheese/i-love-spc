#!/usr/bin/env python3
"""public/assets/og.png (1200x630) 를 만든다.

OG 이미지는 저장소에 커밋된 결과물을 그대로 쓴다. 이 스크립트는 그 결과물을
다시 만들 수 있게 남겨 두는 재현용 도구다. (Playwright 필요 — 로컬/CI 공통 아님)

  LD_LIBRARY_PATH=/workspace/.cache/playwright-libs python3 tools/build_og.py
"""
import json
import pathlib

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "public" / "assets" / "og.png"


def card(data: dict) -> str:
    summary = data["summary"]
    rows = [
        ("소비자 브랜드", f'{summary["brands"]}'),
        ("핵심 계열사", f'{summary["subsidiaries"]}'),
        ("사법 리스크", f'{summary["criminalCases"]}건'),
        ("산재 사망", f'{summary["fatalities"]}명'),
        ("오너 일가 지분", f'{summary["ownerStake"]}%'),
    ]
    row_html = "".join(
        f'<div class="row"><span>{label}</span><b>{value}</b></div>' for label, value in rows
    )
    return f"""
<div class="receipt">
  <p class="receipt-brand">SPC GROUP · HAPPY ARCHIVE</p>
  <p class="receipt-title">i &#10084; spc</p>
  <p class="receipt-sub">기록 영수증 · {data["meta"]["asOfLabel"]}</p>
  <div class="dashed"></div>
  {row_html}
  <div class="dashed"></div>
  <div class="row accent"><span>적립 포인트</span><b>0 P</b></div>
  <div class="barcode"></div>
  <p class="receipt-foot">본 영수증은 기록용입니다</p>
</div>
"""


def html(data: dict) -> str:
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<style>
  @font-face {{ font-family: "NotoKR"; src: local("Noto Sans CJK KR"); }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1200px; height: 630px; }}
  body {{
    font-family: "NotoKR", "Noto Sans CJK KR", sans-serif;
    background:
      radial-gradient(900px 520px at 8% -10%, #e0f2fe 0%, rgba(224,242,254,0) 62%),
      radial-gradient(660px 420px at 96% 108%, #fef3c7 0%, rgba(254,243,199,0) 60%),
      #fbfcfe;
    color: #0c192c;
    position: relative;
    overflow: hidden;
    display: flex;
    align-items: center;
    padding: 0 64px 64px 72px;
  }}
  .sprinkle {{ position: absolute; border-radius: 999px; background: #fed400; opacity: .55; }}
  .s1 {{ width: 16px; height: 16px; left: 60px; top: 84px; }}
  .s2 {{ width: 10px; height: 10px; left: 128px; top: 58px; background: #009fe3; opacity: .35; }}
  .s3 {{ width: 12px; height: 12px; left: 44px; bottom: 150px; background: #009fe3; opacity: .28; }}
  .s4 {{ width: 18px; height: 18px; right: 470px; top: 96px; opacity: .45; }}

  .left {{ flex: 1 1 auto; max-width: 700px; padding-bottom: 8px; }}
  .badge {{
    display: inline-block; font-size: 15px; font-weight: 700; letter-spacing: .22em;
    color: #0284c7; padding: 8px 16px; border: 1.5px solid #bae6fd; border-radius: 999px;
    background: #f0f9ff; margin-bottom: 28px;
  }}
  .logo {{
    display: flex; align-items: baseline; gap: 10px;
    font-size: 132px; line-height: .95; font-weight: 900; letter-spacing: -.06em;
    color: #009fe3; -webkit-text-stroke: 1.6px #009fe3;
  }}
  .logo .heart {{ color: #fed400; -webkit-text-stroke: 1.6px #fed400; font-size: .78em; }}
  .tagline {{
    margin-top: 26px; font-size: 38px; line-height: 1.24; font-weight: 800;
    letter-spacing: -.035em; color: #0c192c; -webkit-text-stroke: .5px #0c192c;
  }}
  .subtitle {{ margin-top: 16px; font-size: 21px; font-weight: 600; color: #47597a; }}
  .rule {{ width: 74px; height: 7px; border-radius: 999px; background: #fed400; margin-top: 30px; }}
  .foot {{
    position: absolute; left: 0; right: 0; bottom: 0; height: 58px;
    background: #009fe3; color: #fff; display: flex; align-items: center;
    justify-content: space-between; padding: 0 72px; font-size: 14px; letter-spacing: .02em;
  }}
  .foot span:last-child {{ font-family: "Noto Sans Mono CJK KR", monospace; opacity: .92; }}

  .receipt {{
    flex: 0 0 auto; width: 352px; padding: 26px 26px 22px; background: #fff;
    border: 1px solid #c8daf0; border-radius: 6px;
    box-shadow: 0 26px 60px -30px rgba(12, 25, 44, .35), 0 2px 0 #eef4fb;
    transform: rotate(-2.4deg); margin-left: 44px; margin-bottom: 6px;
  }}
  .receipt-brand {{ font-size: 9.5px; letter-spacing: .26em; color: #0284c7; font-weight: 700; }}
  .receipt-title {{ margin-top: 6px; font-size: 34px; font-weight: 900; letter-spacing: -.05em;
    color: #0c192c; -webkit-text-stroke: .5px #0c192c; }}
  .receipt-sub {{ margin-top: 4px; font-size: 12px; color: #64748b; }}
  .dashed {{ margin: 16px 0 12px; border-top: 1.5px dashed #c8daf0; }}
  .row {{ display: flex; justify-content: space-between; align-items: baseline;
    font-size: 15px; color: #334155; padding: 5px 0; }}
  .row b {{ font-family: "Noto Sans Mono CJK KR", monospace; font-size: 17px; color: #0c192c; }}
  .row.accent {{ color: #b45309; }}
  .row.accent b {{ color: #b45309; }}
  .barcode {{
    height: 46px; margin-top: 16px; border-radius: 2px;
    background: repeating-linear-gradient(90deg, #0c192c 0 2px, transparent 2px 4px,
      #0c192c 4px 7px, transparent 7px 8px, #0c192c 8px 11px, transparent 11px 15px);
  }}
  .receipt-foot {{ margin-top: 8px; font-size: 10px; color: #94a3b8; text-align: center; }}
</style></head>
<body>
  <span class="sprinkle s1"></span><span class="sprinkle s2"></span>
  <span class="sprinkle s3"></span><span class="sprinkle s4"></span>
  <div class="left">
    <p class="badge">HAPPY ARCHIVE · 비공식 기록 정리</p>
    <p class="logo">i <span class="heart">&#10084;</span> spc</p>
    <p class="tagline">달콤한 빵 뒤에 숨겨진<br>차가운 기록들</p>
    <p class="subtitle">SPC그룹 재판 · 사건사고 · 계열사 팩트체크 아카이브</p>
    <p class="rule"></p>
  </div>
  {card(data)}
  <div class="foot">
    <span>SPC그룹과 무관한 비공식 · 비영리 기록 아카이브</span>
    <span>i-love-spc.inkstone.workers.dev</span>
  </div>
</body></html>"""


def main() -> int:
    data = json.loads((ROOT / "data" / "spc-data.json").read_text(encoding="utf-8"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        page.set_content(html(data), wait_until="load")
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT))
        browser.close()
    print("wrote", OUT.relative_to(ROOT), OUT.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
