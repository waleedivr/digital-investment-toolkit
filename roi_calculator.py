#!/usr/bin/env python3
"""Return on investment, compound annual growth rate and payback period.

Three questions, one command:

* ROI - how much did the investment gain in total, in percent.
* CAGR - what yearly compounded rate produces that gain.
* Payback - how long until the money comes back, from a monthly cash flow.

Examples
--------
    # 10,000 in, 15,000 out after 3 years
    python3 roi_calculator.py --initial 10000 --final 15000 --years 3

    # same, plus 400 a month coming back
    python3 roi_calculator.py --initial 10000 --final 15000 --years 3 --monthly-cashflow 400

    # no exit value yet, just the payback period
    python3 roi_calculator.py --initial 12000 --monthly-cashflow 650

    python3 roi_calculator.py --initial 12000 --final 20000 --years 2.5 --json

Educational calculator only, not investment advice.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Dict, List, Optional


def calculate(
    initial: float,
    final: Optional[float],
    years: Optional[float],
    monthly_cashflow: Optional[float] = None,
) -> Dict[str, object]:
    """Return ROI, CAGR and payback figures for the given inputs."""
    if initial <= 0:
        raise ValueError("initial investment must be greater than zero")
    if final is not None and final < 0:
        raise ValueError("final value cannot be negative")
    if years is not None and years <= 0:
        raise ValueError("years must be greater than zero")
    if monthly_cashflow is not None and monthly_cashflow < 0:
        raise ValueError("monthly cash flow cannot be negative")

    result: Dict[str, object] = {
        "initial": round(initial, 2),
        "final": round(final, 2) if final is not None else None,
        "years": years,
        "monthly_cashflow": monthly_cashflow,
    }

    if final is not None:
        gain = final - initial
        roi = gain / initial * 100
        result["gain"] = round(gain, 2)
        result["roi_pct"] = round(roi, 2)
        if years:
            cagr = ((final / initial) ** (1 / years) - 1) * 100
            result["cagr_pct"] = round(cagr, 2)
            result["simple_annual_pct"] = round(roi / years, 2)
    else:
        result["gain"] = None
        result["roi_pct"] = None

    if monthly_cashflow:
        months = initial / monthly_cashflow
        result["payback_months"] = round(months, 2)
        result["payback_years"] = round(months / 12, 2)
        result["payback_text"] = (
            f"{int(months)} months" if months == int(months) else f"{months:.1f} months"
        )
    else:
        result["payback_months"] = None

    return result


def money(value: float, currency: str = "EGP") -> str:
    return f"{value:,.0f} {currency}"


def render(result: Dict[str, object], currency: str = "EGP") -> str:
    lines = ["Return on investment", "=" * 19]
    lines.append(f"Invested        {money(result['initial'], currency)}")  # type: ignore[arg-type]
    if result["final"] is not None:
        lines.append(f"Current value   {money(result['final'], currency)}")  # type: ignore[arg-type]
        gain = float(result["gain"])
        lines.append(
            f"Gain            {'+' if gain >= 0 else '-'}{money(abs(gain), currency)}"
        )
        lines.append(f"ROI             {float(result['roi_pct']):+.2f}%")
        if result.get("cagr_pct") is not None:
            lines.append(f"CAGR            {float(result['cagr_pct']):+.2f}% per year")
            lines.append(f"Simple annual   {float(result['simple_annual_pct']):+.2f}% per year")
            lines.append(f"Holding period  {result['years']} years")
    else:
        lines.append("Current value   not supplied (payback only)")

    if result["payback_months"] is not None:
        lines.append("")
        lines.append(f"Monthly inflow  {money(result['monthly_cashflow'], currency)}")  # type: ignore[arg-type]
        lines.append(f"Payback         {result['payback_text']} ({result['payback_years']} years)")

    lines += ["", "Educational calculation only, not investment advice."]
    return "\n".join(lines)


def render_markdown(result: Dict[str, object], currency: str = "EGP") -> str:
    rows = [("Invested", money(result["initial"], currency))]  # type: ignore[arg-type]
    if result["final"] is not None:
        rows.append(("Current value", money(result["final"], currency)))  # type: ignore[arg-type]
        rows.append(("Gain", money(result["gain"], currency)))  # type: ignore[arg-type]
        rows.append(("ROI", f"{float(result['roi_pct']):+.2f}%"))
        if result.get("cagr_pct") is not None:
            rows.append(("CAGR", f"{float(result['cagr_pct']):+.2f}% per year"))
            rows.append(("Holding period", f"{result['years']} years"))
    if result["payback_months"] is not None:
        rows.append(("Monthly inflow", money(result["monthly_cashflow"], currency)))  # type: ignore[arg-type]
        rows.append(("Payback", str(result["payback_text"])))

    out = ["### Returns", "", "| Measure | Value |", "| --- | --- |"]
    out += [f"| {k} | {v} |" for k, v in rows]
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Calculate ROI, CAGR and payback period for an investment.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--initial", type=float, required=True, help="amount invested")
    p.add_argument("--final", type=float, help="current or exit value of the investment")
    p.add_argument("--years", type=float, help="holding period in years (needed for CAGR)")
    p.add_argument("--monthly-cashflow", type=float, help="monthly cash the asset returns, for payback")
    p.add_argument("--currency", default="EGP", help="currency label (default: EGP)")
    p.add_argument("--json", action="store_true", help="print JSON instead of a table")
    p.add_argument("--md", action="store_true", help="print a Markdown section")
    return p


def main(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.final is None and args.monthly_cashflow is None:
        print("error: give --final, --monthly-cashflow, or both", file=sys.stderr)
        return 2
    if args.final is not None and args.years is None:
        print("error: --years is required with --final (for CAGR)", file=sys.stderr)
        return 2
    try:
        result = calculate(args.initial, args.final, args.years, args.monthly_cashflow)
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
