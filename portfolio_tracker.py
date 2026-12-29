#!/usr/bin/env python3
"""Track a portfolio of digital assets: value, profit/loss and allocation.

Reads a CSV where each row is one holding:

    asset,type,units,cost_per_unit,current_price_per_unit
    example.com,domain,1,40000,65000
    @myaccount,account,1,15000,12000

`units` is 1 for a single asset and more than 1 when a holding is split into
shares. Cost and value are units x price per unit.

Output: a table per holding, portfolio totals, the best and worst holdings by
return, and a concentration flag for any holding above the limit.

Educational calculator only, not investment advice.

Examples
--------
    python3 portfolio_tracker.py sample_portfolio.csv
    python3 portfolio_tracker.py holdings.csv --json
    python3 portfolio_tracker.py holdings.csv --md --limit 30
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from typing import Dict, List

REQUIRED_COLUMNS = ["asset", "type", "units", "cost_per_unit", "current_price_per_unit"]


def load_portfolio(path: str) -> List[Dict[str, object]]:
    holdings: List[Dict[str, object]] = []
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("the CSV is empty")
        missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"missing columns: {', '.join(missing)}")
        for number, row in enumerate(reader, start=2):
            name = (row.get("asset") or "").strip()
            if not name:
                continue
            try:
                units = float(row["units"])
                cost = float(row["cost_per_unit"])
                price = float(row["current_price_per_unit"])
            except (TypeError, ValueError):
                raise ValueError(f"line {number}: units and prices must be numbers")
            if units <= 0:
                raise ValueError(f"line {number}: units must be greater than zero")
            if cost < 0 or price < 0:
                raise ValueError(f"line {number}: prices cannot be negative")
            holdings.append(
                {
                    "asset": name,
                    "type": (row.get("type") or "other").strip() or "other",
                    "units": units,
                    "cost_per_unit": cost,
                    "current_price_per_unit": price,
                }
            )
    if not holdings:
        raise ValueError("no holdings found in the CSV")
    return holdings


def analyse(holdings: List[Dict[str, object]], concentration_limit: float = 40.0) -> Dict[str, object]:
    rows: List[Dict[str, object]] = []
    total_cost = 0.0
    total_value = 0.0

    for h in holdings:
        units = float(h["units"])  # type: ignore[arg-type]
        cost = units * float(h["cost_per_unit"])  # type: ignore[arg-type]
        value = units * float(h["current_price_per_unit"])  # type: ignore[arg-type]
        total_cost += cost
        total_value += value
        rows.append({**h, "cost": cost, "value": value})

    for row in rows:
        cost = float(row["cost"])
        value = float(row["value"])
        row["pnl"] = value - cost
        row["return_pct"] = (value - cost) / cost * 100 if cost else 0.0
        row["allocation_pct"] = value / total_value * 100 if total_value else 0.0

    by_return = sorted(rows, key=lambda r: float(r["return_pct"]))
    worst = by_return[0]
    best = by_return[-1]
    over = [r for r in rows if float(r["allocation_pct"]) > concentration_limit]

    by_type: Dict[str, float] = {}
    for row in rows:
        by_type[str(row["type"])] = by_type.get(str(row["type"]), 0.0) + float(row["value"])

    total_pnl = total_value - total_cost
    return {
        "holdings": sorted(rows, key=lambda r: float(r["value"]), reverse=True),
        "totals": {
            "cost": round(total_cost, 2),
            "value": round(total_value, 2),
            "pnl": round(total_pnl, 2),
            "return_pct": round(total_pnl / total_cost * 100, 2) if total_cost else 0.0,
            "count": len(rows),
        },
        "best": {"asset": best["asset"], "return_pct": round(float(best["return_pct"]), 2)},
        "worst": {"asset": worst["asset"], "return_pct": round(float(worst["return_pct"]), 2)},
        "concentration_limit": concentration_limit,
        "over_limit": [
            {"asset": r["asset"], "allocation_pct": round(float(r["allocation_pct"]), 2)} for r in over
        ],
        "by_type": {k: round(v, 2) for k, v in sorted(by_type.items(), key=lambda kv: kv[1], reverse=True)},
    }


def money(value: float, currency: str = "EGP") -> str:
    return f"{value:,.0f} {currency}"


def render(result: Dict[str, object], currency: str = "EGP") -> str:
    rows = result["holdings"]  # type: ignore[index]
    totals = result["totals"]  # type: ignore[index]

    name_w = max([len("Asset")] + [len(str(r["asset"])) for r in rows])
    header = (
        f"{'Asset':<{name_w}}  {'Type':<10}  {'Cost':>14}  {'Value':>14}  "
        f"{'P/L':>14}  {'Return':>8}  {'Share':>7}"
    )
    lines = ["Portfolio", "=" * 9, header, "-" * len(header)]
    for r in rows:
        pnl = float(r["pnl"])
        lines.append(
            f"{str(r['asset']):<{name_w}}  {str(r['type']):<10}  "
            f"{money(float(r['cost']), currency):>14}  {money(float(r['value']), currency):>14}  "
            f"{('+' if pnl >= 0 else '-') + money(abs(pnl), currency):>14}  "
            f"{float(r['return_pct']):>7.1f}%  {float(r['allocation_pct']):>6.1f}%"
        )
    lines.append("-" * len(header))
    lines.append(
        f"{'TOTAL':<{name_w}}  {'':<10}  {money(totals['cost'], currency):>14}  "
        f"{money(totals['value'], currency):>14}  "
        f"{('+' if totals['pnl'] >= 0 else '-') + money(abs(totals['pnl']), currency):>14}  "
        f"{totals['return_pct']:>7.1f}%  {100.0:>6.1f}%"
    )
    lines += ["", f"Holdings        {totals['count']}"]
    lines.append(f"Best return     {result['best']['asset']} ({result['best']['return_pct']:+.1f}%)")  # type: ignore[index]
    lines.append(f"Worst return    {result['worst']['asset']} ({result['worst']['return_pct']:+.1f}%)")  # type: ignore[index]
    lines.append("By type         " + ", ".join(f"{k}: {money(v, currency)}" for k, v in result["by_type"].items()))  # type: ignore[index]

    over = result["over_limit"]  # type: ignore[index]
    lines.append("")
    if over:
        for item in over:
            lines.append(
                f"Concentration   {item['asset']} is {item['allocation_pct']:.1f}% of the portfolio "
                f"(limit {result['concentration_limit']:.0f}%)"
            )
    else:
        lines.append(f"Concentration   no holding above {result['concentration_limit']:.0f}%")
    lines.append("")
    lines.append("Educational tracking only, not investment advice.")
    return "\n".join(lines)


def render_markdown(result: Dict[str, object], currency: str = "EGP") -> str:
    rows = result["holdings"]  # type: ignore[index]
    totals = result["totals"]  # type: ignore[index]
    out = [
        "### Portfolio",
        "",
        "| Asset | Type | Cost | Value | P/L | Return | Share |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        out.append(
            f"| {r['asset']} | {r['type']} | {money(float(r['cost']), currency)} | "
            f"{money(float(r['value']), currency)} | "
            f"{('+' if float(r['pnl']) >= 0 else '-') + money(abs(float(r['pnl'])), currency)} | "
            f"{float(r['return_pct']):+.1f}% | {float(r['allocation_pct']):.1f}% |"
        )
    out.append(
        f"| **Total** |  | **{money(totals['cost'], currency)}** | **{money(totals['value'], currency)}** | "
        f"**{('+' if totals['pnl'] >= 0 else '-') + money(abs(totals['pnl']), currency)}** | "
        f"**{totals['return_pct']:+.1f}%** | 100% |"
    )
    out += [
        "",
        f"- Holdings: {totals['count']}",
        f"- Best return: {result['best']['asset']} ({result['best']['return_pct']:+.1f}%)",  # type: ignore[index]
        f"- Worst return: {result['worst']['asset']} ({result['worst']['return_pct']:+.1f}%)",  # type: ignore[index]
    ]
    over = result["over_limit"]  # type: ignore[index]
    if over:
        for item in over:
            out.append(
                f"- Concentration: {item['asset']} is {item['allocation_pct']:.1f}% of the portfolio "
                f"(limit {result['concentration_limit']:.0f}%)"
            )
    else:
        out.append(f"- Concentration: no holding above {result['concentration_limit']:.0f}%")
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Track value, profit/loss and allocation of a digital asset portfolio.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("csv_path", help="CSV file with the holdings")
    p.add_argument("--limit", type=float, default=40.0, help="concentration limit in percent (default: 40)")
    p.add_argument("--currency", default="EGP", help="currency label (default: EGP)")
    p.add_argument("--json", action="store_true", help="print JSON instead of a table")
    p.add_argument("--md", action="store_true", help="print a Markdown section")
    return p


def main(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        holdings = load_portfolio(args.csv_path)
        result = analyse(holdings, args.limit)
    except FileNotFoundError:
        print(f"error: file not found: {args.csv_path}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    result["currency"] = args.currency
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.md:
        print(render_markdown(result, args.currency))
    else:
        print(render(result, args.currency))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
