#!/usr/bin/env python3
"""Tests for the digital investment toolkit. Standard library only.

    python3 -m unittest -v test_tools.py
"""

from __future__ import annotations

import csv
import os
import tempfile
import unittest

import asset_valuation
import portfolio_tracker
import risk_scorer
import roi_calculator


class TestAssetValuation(unittest.TestCase):
    def test_revenue_and_profit_ranges(self):
        result = asset_valuation.value_asset(
            asset="example.com",
            asset_type="domain",
            annual_revenue=10000,
            annual_costs=2000,
        )
        # domain preset: revenue 2x-4x, profit 8x-15x, profit = 8000
        self.assertEqual(result["revenue_value"], [20000.0, 40000.0])
        self.assertEqual(result["profit_value"], [64000.0, 120000.0])
        # blended = average of the two ranges
        self.assertEqual(result["estimate"]["low"], 42000.0)
        self.assertEqual(result["estimate"]["high"], 80000.0)
        self.assertEqual(result["estimate"]["mid"], 61000.0)

    def test_multiple_override(self):
        result = asset_valuation.value_asset(
            asset="x",
            asset_type="app",
            annual_revenue=1000,
            annual_costs=500,
            revenue_multiple=(1, 1),
            profit_multiple=(2, 2),
        )
        self.assertEqual(result["estimate"]["low"], 1000.0)
        self.assertEqual(result["estimate"]["high"], 1000.0)

    def test_loss_making_asset_rejected(self):
        with self.assertRaises(ValueError):
            asset_valuation.value_asset("x", "domain", 1000, 1500)

    def test_parse_range(self):
        self.assertEqual(asset_valuation.parse_range("2,5"), (2.0, 5.0))
        self.assertEqual(asset_valuation.parse_range("3"), (3.0, 3.0))
        self.assertEqual(asset_valuation.parse_range("5,2"), (2.0, 5.0))
        with self.assertRaises(ValueError):
            asset_valuation.parse_range("0")


class TestPortfolioTracker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        writer = csv.writer(self.tmp)
        writer.writerow(["asset", "type", "units", "cost_per_unit", "current_price_per_unit"])
        writer.writerow(["a.com", "domain", 1, 1000, 1500])
        writer.writerow(["b.com", "domain", 2, 500, 400])
        self.tmp.close()

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_totals(self):
        result = portfolio_tracker.analyse(portfolio_tracker.load_portfolio(self.tmp.name))
        self.assertEqual(result["totals"]["cost"], 2000.0)
        self.assertEqual(result["totals"]["value"], 2300.0)
        self.assertEqual(result["totals"]["pnl"], 300.0)
        self.assertEqual(result["totals"]["return_pct"], 15.0)
        self.assertEqual(result["totals"]["count"], 2)

    def test_allocation_sums_to_100(self):
        result = portfolio_tracker.analyse(portfolio_tracker.load_portfolio(self.tmp.name))
        total = sum(float(h["allocation_pct"]) for h in result["holdings"])
        self.assertAlmostEqual(total, 100.0, places=2)

    def test_best_and_worst(self):
        result = portfolio_tracker.analyse(portfolio_tracker.load_portfolio(self.tmp.name))
        self.assertEqual(result["best"]["asset"], "a.com")
        self.assertEqual(result["worst"]["asset"], "b.com")

    def test_concentration_flag(self):
        result = portfolio_tracker.analyse(portfolio_tracker.load_portfolio(self.tmp.name), 50)
        self.assertEqual(len(result["over_limit"]), 1)
        self.assertEqual(result["over_limit"][0]["asset"], "a.com")

    def test_missing_column(self):
        bad = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        bad.write("asset,units\nx,1\n")
        bad.close()
        with self.assertRaises(ValueError):
            portfolio_tracker.load_portfolio(bad.name)
        os.unlink(bad.name)


class TestRoiCalculator(unittest.TestCase):
    def test_roi_and_cagr(self):
        result = roi_calculator.calculate(initial=10000, final=15000, years=3)
        self.assertEqual(result["gain"], 5000.0)
        self.assertEqual(result["roi_pct"], 50.0)
        self.assertAlmostEqual(result["cagr_pct"], 14.47, places=2)

    def test_doubling_in_one_year(self):
        result = roi_calculator.calculate(initial=1000, final=2000, years=1)
        self.assertAlmostEqual(result["cagr_pct"], 100.0, places=2)

    def test_payback(self):
        result = roi_calculator.calculate(initial=12000, final=None, years=None, monthly_cashflow=650)
        self.assertAlmostEqual(result["payback_months"], 18.46, places=2)
        self.assertEqual(result["payback_years"], 1.54)

    def test_loss(self):
        result = roi_calculator.calculate(initial=1000, final=800, years=1)
        self.assertEqual(result["roi_pct"], -20.0)
        self.assertAlmostEqual(result["cagr_pct"], -20.0, places=2)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            roi_calculator.calculate(initial=0, final=100, years=1)


class TestRiskScorer(unittest.TestCase):
    def setUp(self):
        self.portfolio = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        writer = csv.writer(self.portfolio)
        writer.writerow(["asset", "type", "units", "cost_per_unit", "current_price_per_unit"])
        writer.writerow(["a", "domain", 1, 100, 900])
        writer.writerow(["b", "domain", 1, 100, 100])
        self.portfolio.close()

        self.risk = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        writer = csv.writer(self.risk)
        writer.writerow(["asset", "volatility", "liquidity", "counterparty"])
        writer.writerow(["a", 2, 2, 2])
        writer.writerow(["b", 8, 8, 8])
        self.risk.close()

    def tearDown(self):
        os.unlink(self.portfolio.name)
        os.unlink(self.risk.name)

    def test_weighted_score(self):
        result = risk_scorer.analyse(self.portfolio.name, self.risk.name, concentration_limit=100)
        # asset a scores 20 at 90% weight, asset b scores 80 at 10%: 18 + 8 = 26
        self.assertAlmostEqual(result["score"], 26.0, places=1)
        self.assertEqual(result["band"], "low")
        self.assertEqual(result["concentration_penalty"], 0.0)

    def test_concentration_penalty_applied(self):
        result = risk_scorer.analyse(self.portfolio.name, self.risk.name, concentration_limit=40)
        # largest holding is 90%, so penalty = (90-40) * 0.5 = 25, capped at 15
        self.assertEqual(result["concentration_penalty"], 15.0)
        self.assertGreater(result["score"], result["weighted_component"])

    def test_band_thresholds(self):
        self.assertEqual(risk_scorer.band_for(29.9), "low")
        self.assertEqual(risk_scorer.band_for(30), "medium")
        self.assertEqual(risk_scorer.band_for(60), "medium")
        self.assertEqual(risk_scorer.band_for(60.1), "high")

    def test_missing_risk_row(self):
        risk = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        writer = csv.writer(risk)
        writer.writerow(["asset", "volatility", "liquidity", "counterparty"])
        writer.writerow(["a", 2, 2, 2])
        risk.close()
        with self.assertRaises(ValueError):
            risk_scorer.analyse(self.portfolio.name, risk.name)
        os.unlink(risk.name)

    def test_out_of_range_input(self):
        risk = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        writer = csv.writer(risk)
        writer.writerow(["asset", "volatility", "liquidity", "counterparty"])
        writer.writerow(["a", 11, 2, 2])
        writer.writerow(["b", 2, 2, 2])
        risk.close()
        with self.assertRaises(ValueError):
            risk_scorer.analyse(self.portfolio.name, risk.name)
        os.unlink(risk.name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
