#!/usr/bin/env python3
"""Estimate the value of a digital asset from its revenue, costs and multiples.

A digital asset here is a domain name, a social media account, a content
project or an app. The tool multiplies annual revenue and annual profit by a
range of market multiples for that asset type, then blends the two ranges into
a single low / mid / high estimate.

Educational calculator only. It produces arithmetic from the numbers you give
it, not a valuation opinion and not investment advice.

Examples
--------
    python3 asset_valuation.py --asset "example.com" --type domain \
        --annual-revenue 12000 --annual-costs 2000

    python3 asset_valuation.py --asset "myapp" --type app \
        --annual-revenue 90000 --annual-costs 55000 --json

    # override the built-in multiple ranges
    python3 asset_valuation.py --asset "shop.eg" --type project \
        --annual-revenue 40000 --annual-costs 15000 \
        --revenue-multiple 2.5,5 --profit-multiple 8,14
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Dict, List, Tuple

# Revenue and profit multiple ranges by asset type.
# Sources of these ranges are general marketplace rules of thumb; they are
# deliberately wide because real deals vary a lot.
PRESETS: Dict[str, Dict[str, object]] = {
    "domain": {
        "label": "Domain name",
        "revenue": (2.0, 4.0),
        "profit": (8.0, 15.0),
    },
    "account": {
        "label": "Social media account",
        "revenue": (1.5, 3.0),
        "profit": (6.0, 12.0),
    },
    "project": {
        "label": "Content or community project",
        "revenue": (3.0, 6.0),
        "profit": (10.0, 20.0),
    },
    "app": {
        "label": "App or SaaS product",
        "revenue": (4.0, 8.0),
        "profit": (15.0, 30.0),
    },
}


def parse_range(text: str) -> Tuple[float, float]:
    """Parse "2,5" or "2.5" into a (low, high) tuple."""
    parts = [p.strip() for p in text.replace("x", "").split(",") if p.strip()]
    if len(parts) == 1:
        low = high = float(parts[0])
    elif len(parts) == 2:
        low, high = float(parts[0]), float(parts[1])
    else:
        raise ValueError("multiple must be 'value' or 'low,high'")
    if low <= 0 or high <= 0:
        raise ValueError("multiples must be greater than zero")
    if high < low:
        low, high = high, low
    return low, high


def value_asset(
    asset: str,
    asset_type: str,
    annual_revenue: float,
    annual_costs: float,
    revenue_multiple: Tuple[float, float] | None = None,
    profit_multiple: Tuple[float, float] | None = None,
) -> Dict[str, object]:
    """Return the valuation breakdown as a dictionary."""
    if asset_type not in PRESETS:
        raise ValueError(f"unknown asset type: {asset_type}")
    if annual_revenue < 0 or annual_costs < 0:
        raise ValueError("revenue and costs cannot be negative")
    if annual_costs > annual_revenue:
        raise ValueError("costs are higher than revenue: the asset is loss making")

    preset = PRESETS[asset_type]
    rev_low_m, rev_high_m = revenue_multiple or preset["revenue"]  # type: ignore[misc]
    pro_low_m, pro_high_m = profit_multiple or preset["profit"]  # type: ignore[misc]

    profit = annual_revenue - annual_costs
    margin = profit / annual_revenue if annual_revenue else 0.0

    rev_low = annual_revenue * rev_low_m
    rev_high = annual_revenue * rev_high_m
    pro_low = profit * pro_low_m
    pro_high = profit * pro_high_m

    low = (rev_low + pro_low) / 2
    high = (rev_high + pro_high) / 2
    mid = (low + high) / 2

    notes: List[str] = []
    if margin < 0.2:
        notes.append("Profit margin is under 20%: profit multiples dominate the estimate and small cost changes move it a lot.")
    if margin > 0.85:
        notes.append("Profit margin is above 85%: the asset is close to pure revenue, so the revenue multiple matters more.")
    if annual_revenue < 1000:
        notes.append("Revenue is very small: market multiples are unreliable at this size.")
    if not notes:
        notes.append("Revenue and profit are in a range where both multiples carry weight.")

    return {
        "asset": asset,
        "type": asset_type,
        "type_label": preset["label"],
        "annual_revenue": round(annual_revenue, 2),
        "annual_costs": round(annual_costs, 2),
        "annual_profit": round(profit, 2),
        "profit_margin": round(margin, 4),
        "revenue_multiple": [rev_low_m, rev_high_m],
        "profit_multiple": [pro_low_m, pro_high_m],
        "revenue_value": [round(rev_low, 2), round(rev_high, 2)],
        "profit_value": [round(pro_low, 2), round(pro_high, 2)],
        "estimate": {"low": round(low, 2), "mid": round(mid, 2), "high": round(high, 2)},
        "notes": notes,
    }


def money(value: float, currency: str = "EGP") -> str:
    return f"{value:,.0f} {currency}"


def render(result: Dict[str, object], currency: str = "EGP") -> str:
    est = result["estimate"]  # type: ignore[index]
    rev = result["revenue_multiple"]  # type: ignore[index]
    pro = result["profit_multiple"]  # type: ignore[index]
    rev_v = result["revenue_value"]  # type: ignore[index]
    pro_v = result["profit_value"]  # type: ignore[index]

    lines = [
        "Digital asset valuation",
        "=" * 23,
        f"Asset            {result['asset']}",
        f"Type             {result['type_label']}",
        f"Annual revenue   {money(result['annual_revenue'], currency)}",  # type: ignore[arg-type]
        f"Annual costs     {money(result['annual_costs'], currency)}",  # type: ignore[arg-type]
        f"Annual profit    {money(result['annual_profit'], currency)}"  # type: ignore[arg-type]
        f"  (margin {result['profit_margin'] * 100:.1f}%)",
        "",
        f"Revenue multiple {rev[0]:.1f}x - {rev[1]:.1f}x  ->  "
        f"{money(rev_v[0], currency)} - {money(rev_v[1], currency)}",
        f"Profit multiple  {pro[0]:.1f}x - {pro[1]:.1f}x  ->  "
        f"{money(pro_v[0], currency)} - {money(pro_v[1], currency)}",
        "",
        f"Blended estimate {money(est['low'], currency)} - {money(est['high'], currency)}",
        f"Midpoint         {money(est['mid'], currency)}",
        "",
        "Notes:",
    ]
    lines += [f"- {note}" for note in result["notes"]]  # type: ignore[index]
    lines += [
        "",
        "This is arithmetic on the inputs you supplied, not a valuation opinion.",
    ]
    return "\n".join(lines)


def render_markdown(result: Dict[str, object], currency: str = "EGP") -> str:
    est = result["estimate"]  # type: ignore[index]
    rows = [
        ("Asset", result["asset"]),
        ("Type", result["type_label"]),
        ("Annual revenue", money(result["annual_revenue"], currency)),  # type: ignore[arg-type]
        ("Annual costs", money(result["annual_costs"], currency)),  # type: ignore[arg-type]
        ("Annual profit", money(result["annual_profit"], currency)),  # type: ignore[arg-type]
        ("Profit margin", f"{result['profit_margin'] * 100:.1f}%"),
        (
            "Revenue multiple",
            f"{result['revenue_multiple'][0]:.1f}x - {result['revenue_multiple'][1]:.1f}x",  # type: ignore[index]
        ),
        (
            "Profit multiple",
            f"{result['profit_multiple'][0]:.1f}x - {result['profit_multiple'][1]:.1f}x",  # type: ignore[index]
        ),
        ("Estimate (low - high)", f"{money(est['low'], currency)} - {money(est['high'], currency)}"),
        ("Estimate (midpoint)", money(est["mid"], currency)),
    ]
    out = ["### Valuation", "", "| Field | Value |", "| --- | --- |"]
    out += [f"| {k} | {v} |" for k, v in rows]
    out += ["", "Notes:"]
    out += [f"- {note}" for note in result["notes"]]  # type: ignore[index]
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Estimate a digital asset value from revenue, costs and multiples.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--asset", required=True, help="name of the asset, e.g. example.com")
    p.add_argument("--type", default="project", choices=sorted(PRESETS), help="asset type (default: project)")
    p.add_argument("--annual-revenue", type=float, required=True, help="annual revenue in the chosen currency")
    p.add_argument("--annual-costs", type=float, default=0.0, help="annual running costs (default: 0)")
    p.add_argument("--revenue-multiple", help="override revenue multiple, e.g. 2,5")
    p.add_argument("--profit-multiple", help="override profit multiple, e.g. 8,15")
    p.add_argument("--currency", default="EGP", help="currency label (default: EGP)")
    p.add_argument("--json", action="store_true", help="print JSON instead of a table")
    p.add_argument("--md", action="store_true", help="print a Markdown section")
    return p


def main(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = value_asset(
            asset=args.asset,
            asset_type=args.type,
            annual_revenue=args.annual_revenue,
            annual_costs=args.annual_costs,
            revenue_multiple=parse_range(args.revenue_multiple) if args.revenue_multiple else None,
            profit_multiple=parse_range(args.profit_multiple) if args.profit_multiple else None,
        )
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
