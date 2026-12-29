#!/usr/bin/env python3
"""Score the risk of a digital asset portfolio from simple, explicit inputs.

Each holding gets three risk inputs on a 0-10 scale, where 10 is the riskiest:

    volatility    how much the value swings year to year
    liquidity     how hard it is to sell quickly at a fair price
    counterparty  platform, custodian or buyer risk (account bans, payment holds)

The tool weights those by each holding's share of the portfolio, adds a
concentration penalty for any holding above the limit, and reports a 0-100
score with a band.

This is a mechanical scoring model on inputs you choose. It is not a risk
assessment of any asset, not a recommendation to buy, sell or rebalance, and
not investment advice.

Examples
--------
    python3 risk_scorer.py --portfolio sample_portfolio.csv --risk sample_risk.csv
    python3 risk_scorer.py --portfolio sample_portfolio.csv --risk sample_risk.csv --json
    python3 risk_scorer.py --portfolio sample_portfolio.csv --risk sample_risk.csv --limit 30
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from typing import Dict, List

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from portfolio_tracker import load_portfolio  # noqa: E402

RISK_COLUMNS = ["asset", "volatility", "liquidity", "counterparty"]
WEIGHTS = {"volatility": 0.45, "liquidity": 0.30, "counterparty": 0.25}


def load_risk(path: str) -> Dict[str, Dict[str, float]]:
    scores: Dict[str, Dict[str, float]] = {}
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("the risk CSV is empty")
        missing = [c for c in RISK_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"missing columns in risk CSV: {', '.join(missing)}")
        for number, row in enumerate(reader, start=2):
            name = (row.get("asset") or "").strip()
            if not name:
                continue
            values: Dict[str, float] = {}
            for column in RISK_COLUMNS[1:]:
                try:
                    value = float(row[column])
                except (TypeError, ValueError):
                    raise ValueError(f"line {number}: {column} must be a number between 0 and 10")
                if not 0 <= value <= 10:
                    raise ValueError(f"line {number}: {column} must be between 0 and 10")
                values[column] = value
            scores[name] = values
    if not scores:
        raise ValueError("no risk rows found")
    return scores


def band_for(score: float) -> str:
    if score < 30:
        return "low"
    if score <= 60:
        return "medium"
    return "high"


def analyse(
    portfolio_path: str,
    risk_path: str,
    concentration_limit: float = 40.0,
) -> Dict[str, object]:
    holdings = load_portfolio(portfolio_path)
    risk = load_risk(risk_path)

    names = {str(h["asset"]) for h in holdings}
    missing = sorted(names - set(risk))
    if missing:
        raise ValueError("no risk inputs for: " + ", ".join(missing))

    total_value = 0.0
    for h in holdings:
        total_value += float(h["units"]) * float(h["current_price_per_unit"])
    if total_value <= 0:
        raise ValueError("portfolio value must be greater than zero")

    rows: List[Dict[str, object]] = []
    weighted = 0.0
    for h in holdings:
        name = str(h["asset"])
        value = float(h["units"]) * float(h["current_price_per_unit"])
        share = value / total_value
        r = risk[name]
        asset_score = 10 * (
            WEIGHTS["volatility"] * r["volatility"]
            + WEIGHTS["liquidity"] * r["liquidity"]
            + WEIGHTS["counterparty"] * r["counterparty"]
        )
        weighted += share * asset_score
        rows.append(
            {
                "asset": name,
                "share_pct": round(share * 100, 2),
                "volatility": r["volatility"],
                "liquidity": r["liquidity"],
                "counterparty": r["counterparty"],
                "asset_score": round(asset_score, 1),
            }
        )

    top_share = max(float(r["share_pct"]) for r in rows)
    penalty = 0.0
    if top_share > concentration_limit:
        penalty = min(15.0, (top_share - concentration_limit) * 0.5)

    score = min(100.0, weighted + penalty)
    rows.sort(key=lambda r: float(r["asset_score"]), reverse=True)

    return {
        "score": round(score, 1),
        "band": band_for(score),
        "weighted_component": round(weighted, 1),
        "concentration_penalty": round(penalty, 1),
        "concentration_limit": concentration_limit,
        "top_share_pct": round(top_share, 2),
        "holdings": rows,
        "weights": WEIGHTS,
    }


def render(result: Dict[str, object]) -> str:
    rows = result["holdings"]  # type: ignore[index]
    name_w = max([len("Asset")] + [len(str(r["asset"])) for r in rows])
    header = (
        f"{'Asset':<{name_w}}  {'Share':>7}  {'Vol':>5}  {'Liq':>5}  "
        f"{'Counter':>7}  {'Score':>6}"
    )
    lines = ["Portfolio risk score", "=" * 20, header, "-" * len(header)]
    for r in rows:
        lines.append(
            f"{str(r['asset']):<{name_w}}  {float(r['share_pct']):>6.1f}%  "
            f"{float(r['volatility']):>5.1f}  {float(r['liquidity']):>5.1f}  "
            f"{float(r['counterparty']):>7.1f}  {float(r['asset_score']):>6.1f}"
        )
    lines.append("-" * len(header))
    lines += [
        "",
        f"Weighted score          {result['weighted_component']}/100",
        f"Concentration penalty   +{result['concentration_penalty']}  "
        f"(largest holding {float(result['top_share_pct']):.1f}%, limit {result['concentration_limit']:.0f}%)",
        f"Total risk score        {result['score']}/100  ->  {str(result['band']).upper()}",
        "",
        "Bands: low < 30, medium 30-60, high > 60.",
        "Weights: volatility 45%, liquidity 30%, counterparty 25%.",
        "",
        "A mechanical score of the inputs you supplied. Not investment advice.",
    ]
    return "\n".join(lines)


def render_markdown(result: Dict[str, object]) -> str:
    rows = result["holdings"]  # type: ignore[index]
    out = [
        "### Risk score",
        "",
        f"**{result['score']}/100 - {str(result['band']).upper()}**",
        "",
        "| Asset | Share | Volatility | Liquidity | Counterparty | Score |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        out.append(
            f"| {r['asset']} | {float(r['share_pct']):.1f}% | {float(r['volatility']):.1f} | "
            f"{float(r['liquidity']):.1f} | {float(r['counterparty']):.1f} | {float(r['asset_score']):.1f} |"
        )
    out += [
        "",
        f"- Weighted score: {result['weighted_component']}/100",
        f"- Concentration penalty: +{result['concentration_penalty']} "
        f"(largest holding {float(result['top_share_pct']):.1f}%, limit {result['concentration_limit']:.0f}%)",
        "- Weights: volatility 45%, liquidity 30%, counterparty 25%. Bands: low < 30, medium 30-60, high > 60.",
    ]
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Score portfolio risk from per-asset risk inputs (0-10).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--portfolio", required=True, help="portfolio CSV (same format as portfolio_tracker.py)")
    p.add_argument("--risk", required=True, help="risk CSV: asset,volatility,liquidity,counterparty")
    p.add_argument("--limit", type=float, default=40.0, help="concentration limit in percent (default: 40)")
    p.add_argument("--json", action="store_true", help="print JSON instead of a table")
    p.add_argument("--md", action="store_true", help="print a Markdown section")
    return p


def main(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = analyse(args.portfolio, args.risk, args.limit)
    except FileNotFoundError as exc:
        print(f"error: file not found: {exc.filename}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.md:
        print(render_markdown(result))
    else:
        print(render(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
