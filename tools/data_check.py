#!/usr/bin/env python3
"""데이터 무결성 및 정적 에셋 정합성 검사."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_JSON = ROOT / "data" / "spc-data.json"
DATA_JS = ROOT / "data" / "spc-data.js"
PUBLIC = ROOT / "public"
ASSETS = ("css/style.css", "js/app.js", "data/spc-data.js", "data/spc-data.json")


def parse_amount(value: str) -> int:
    match = re.search(r"\d+", str(value).replace(",", ""))
    assert match, f"missing numeric amount in {value!r}"
    return int(match.group(0))


def main() -> int:
    data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    summary = data["summary"]
    overwork = data["incidentExtras"]["overwork"]
    pledge = data["incidentExtras"]["pledge"]
    governance = data["governance"]
    podcasts = data["podcasts"]

    assert summary["brands"] == len(data["brands"]), (
        f"summary.brands ({summary['brands']}) != len(brands) ({len(data['brands'])})"
    )
    assert summary["subsidiaries"] == len(data["subsidiaries"]), (
        f"summary.subsidiaries ({summary['subsidiaries']}) != len(subsidiaries) ({len(data['subsidiaries'])})"
    )
    assert summary["criminalCases"] == len(data["trials"]), (
        f"summary.criminalCases ({summary['criminalCases']}) != len(trials) ({len(data['trials'])})"
    )

    accident_fatal = sum(1 for item in data["incidents"] if item.get("fatal"))
    overwork_fatal = len(overwork["items"])
    total_fatal = accident_fatal + overwork_fatal
    assert summary["fatalities"] == total_fatal, (
        f"summary.fatalities ({summary['fatalities']}) != {accident_fatal} + {overwork_fatal}"
    )
    assert overwork["total"] == summary["fatalities"], (
        f"overwork.total ({overwork['total']}) != summary.fatalities ({summary['fatalities']})"
    )

    owner_sum = round(sum(float(o["stake"]) for o in governance["owners"]), 2)
    assert owner_sum == governance["ownerTotal"] == summary["ownerStake"], (
        f"owner stake mismatch: {owner_sum} / {governance['ownerTotal']} / {summary['ownerStake']}"
    )

    assert podcasts["count"] == len(podcasts["episodes"]), (
        f"podcasts.count ({podcasts['count']}) != len(episodes) ({len(podcasts['episodes'])})"
    )

    pledge_items_sum = sum(parse_amount(row["value"]) for row in pledge["items"])
    pledge_spent_sum = sum(parse_amount(row["value"]) for row in pledge["spent"])
    assert pledge_items_sum == 1000, f"pledge.items sum ({pledge_items_sum}) != 1000"
    assert 0 < pledge_spent_sum <= pledge_items_sum, (
        f"pledge.spent sum ({pledge_spent_sum}) out of range (0, {pledge_items_sum}]"
    )

    expected_cards = {
        "사법 리스크": str(summary["criminalCases"]),
        "산재 사망": str(summary["fatalities"]),
        "브랜드 수": str(summary["brands"]),
        "오너 일가 지분": str(summary["ownerStake"]),
    }
    actual_cards = {card["label"]: str(card["value"]) for card in summary["cards"]}
    for label, expected in expected_cards.items():
        assert actual_cards.get(label) == expected, (
            f"summary.cards[{label!r}] ({actual_cards.get(label)!r}) != {expected!r}"
        )

    expected_js = (
        "/* 자동 생성 파일 — 원본은 data/spc-data.json 입니다. 직접 수정하지 마세요. */\n"
        "window.__SPC_DATA__ = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    )
    assert DATA_JS.read_text(encoding="utf-8") == expected_js, "data/spc-data.js is out of sync"

    for rel in ASSETS:
        src = (ROOT / rel).read_bytes()
        dst = (PUBLIC / rel).read_bytes()
        assert src == dst, f"public/{rel} is out of sync with {rel}"

    print(
        f"DATA CHECK PASSED (brands={summary['brands']}, fatalities={total_fatal}, "
        f"pledge_spent={pledge_spent_sum}/{pledge_items_sum})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
