# digital-investment-toolkit

Calculators for people who hold digital assets: domain names, social accounts, content projects, apps and courses. Value an asset, track a portfolio, work out returns, and score how concentrated the risk is. Python 3 standard library only, no installs.

> **Educational tool. Not investment advice.**
> Every number here is arithmetic on inputs you supply. Nothing in this repository is a recommendation to buy, sell or hold any asset, and none of it predicts future value. Talk to a licensed professional before making investment decisions.

---

## What's inside

| Tool | What it does |
| --- | --- |
| `asset_valuation.py` | Estimate a digital asset's value from annual revenue, costs and market multiples for its type |
| `portfolio_tracker.py` | Read a holdings CSV and report value, profit/loss, return per asset and allocation |
| `roi_calculator.py` | ROI, CAGR, simple annual return and payback period |
| `risk_scorer.py` | Score portfolio risk from three inputs per asset, plus a concentration penalty |
| `make_report.py` | Run all four on the sample data and write one Markdown report |

Everything prints a table by default, `--json` for other tools, `--md` for a report section.

---

## Run it

```bash
git clone https://github.com/waleedivr/digital-investment-toolkit.git
cd digital-investment-toolkit
python3 asset_valuation.py --asset "example.com" --type domain --annual-revenue 12000 --annual-costs 2000
```

No dependencies, no virtualenv. Python 3.9 or newer.

### Value an asset

```bash
python3 asset_valuation.py --asset "example.com" --type domain --annual-revenue 12000 --annual-costs 2000
```

```
Digital asset valuation
=======================
Asset            example.com
Type             Domain name
Annual revenue   12,000 EGP
Annual costs     2,000 EGP
Annual profit    10,000 EGP  (margin 83.3%)

Revenue multiple 2.0x - 4.0x  ->  24,000 EGP - 48,000 EGP
Profit multiple  8.0x - 15.0x  ->  80,000 EGP - 150,000 EGP

Blended estimate 52,000 EGP - 99,000 EGP
Midpoint         75,500 EGP
```

Asset types and their default multiple ranges (revenue / profit):

| Type | Revenue multiple | Profit multiple |
| --- | --- | --- |
| `domain` | 2x - 4x | 8x - 15x |
| `account` | 1.5x - 3x | 6x - 12x |
| `project` | 3x - 6x | 10x - 20x |
| `app` | 4x - 8x | 15x - 30x |

Override any range when you have better information: `--revenue-multiple 2.5,5 --profit-multiple 8,14`.

### Track a portfolio

```bash
python3 portfolio_tracker.py sample_portfolio.csv
```

```
Portfolio
=========
Asset              Type                  Cost           Value             P/L    Return    Share
------------------------------------------------------------------------------------------------
app.mysaas.io      app             95,000 EGP     130,000 EGP     +35,000 EGP     36.8%    38.8%
courses.academy    project         55,000 EGP      72,000 EGP     +17,000 EGP     30.9%    21.5%
example.com        domain          42,000 EGP      68,000 EGP     +26,000 EGP     61.9%    20.3%
newsletter.weekly  project         26,000 EGP      41,000 EGP     +15,000 EGP     57.7%    12.2%
@arabic_tech       account         18,000 EGP      14,500 EGP      -3,500 EGP    -19.4%     4.3%
brand.eg           domain          12,000 EGP       9,500 EGP      -2,500 EGP    -20.8%     2.8%
------------------------------------------------------------------------------------------------
TOTAL                             248,000 EGP     335,000 EGP     +87,000 EGP     35.1%   100.0%

Holdings        6
Best return     example.com (+61.9%)
Worst return    brand.eg (-20.8%)
By type         app: 130,000 EGP, project: 113,000 EGP, domain: 77,500 EGP, account: 14,500 EGP

Concentration   no holding above 40%
```

CSV format, one row per holding:

```csv
asset,type,units,cost_per_unit,current_price_per_unit
example.com,domain,1,42000,68000
@arabic_tech,account,1,18000,14500
```

`units` is 1 for a single asset, more when a holding is split into shares. Change the concentration limit with `--limit 30`.

### Returns

```bash
python3 roi_calculator.py --initial 248000 --final 335000 --years 2 --monthly-cashflow 4000
```

```
Invested        248,000 EGP
Current value   335,000 EGP
Gain            +87,000 EGP
ROI             +35.08%
CAGR            +16.22% per year
Simple annual   +17.54% per year
Holding period  2.0 years

Monthly inflow  4,000 EGP
Payback         62 months (5.17 years)
```

CAGR is the yearly compounded rate that turns the invested amount into the current value. It assumes one holding period with no money added or withdrawn. Payback is simply invested amount divided by monthly inflow: it ignores the time value of money and any growth, which is why the tool labels it a payback period and not a return.

### Risk

```bash
python3 risk_scorer.py --portfolio sample_portfolio.csv --risk sample_risk.csv
```

```
Portfolio risk score
====================
Asset                Share    Vol    Liq  Counter   Score
---------------------------------------------------------
@arabic_tech          4.3%    8.0    5.0      9.0    73.5
app.mysaas.io        38.8%    6.0    7.0      5.0    60.5
courses.academy      21.5%    5.0    6.0      4.0    50.5
newsletter.weekly    12.2%    4.0    6.0      3.0    43.5
brand.eg              2.8%    3.0    5.0      2.0    33.5
example.com          20.3%    3.0    4.0      2.0    30.5
---------------------------------------------------------

Weighted score          50.0/100
Concentration penalty   +0.0  (largest holding 38.8%, limit 40%)
Total risk score        50.0/100  ->  MEDIUM
```

Risk inputs, each 0-10 where 10 is riskiest:

- **volatility** - how much the asset's value swings year to year
- **liquidity** - how hard it is to sell quickly at a fair price
- **counterparty** - platform risk: account bans, payment holds, custodian failure

The score is `10 x (0.45 x volatility + 0.30 x liquidity + 0.25 x counterparty)` per asset, weighted by its share of the portfolio. Any holding above the concentration limit adds `0.5` points per percentage point over, capped at 15. Bands: low under 30, medium 30-60, high above 60.

The weights are a starting point, not a truth. They are in `risk_scorer.py` as `WEIGHTS` and you can change them; the score will move, which is the honest lesson about scoring models.

### One report for everything

```bash
python3 make_report.py
# wrote example-report.md
```

The committed [`example-report.md`](example-report.md) is real output from the sample data, not a mock.

---

## Design decisions

- **Standard library only.** These tools get run on servers, in notebooks and on a phone over SSH. `csv`, `argparse`, `json` and `unittest` are enough, and nothing breaks when a dependency moves.
- **Numbers are computed once, in one function per tool.** `value_asset()`, `analyse()`, `calculate()` are pure functions of their arguments, so they can be imported and tested without the command line.
- **Every tool has three outputs.** A table for people, `--json` for piping into something else, `--md` for pasting into a report.
- **The tools refuse nonsense.** Negative prices, units of zero, costs above revenue, risk inputs outside 0-10, missing columns and missing risk rows all fail with a message that names the problem and the line number.
- **No recommendations anywhere.** The code never says buy, sell or rebalance. It reports what the inputs produce.

## Tests

```bash
python3 -m unittest -v test_tools.py
```

19 tests covering the valuation arithmetic, multiple overrides, portfolio totals and allocation, best and worst holdings, concentration flags, ROI and CAGR, negative returns, payback, risk weighting, the concentration penalty and the band thresholds, plus the input validation paths.

## Limits worth knowing

- Multiples are rules of thumb with very wide ranges. Two reasonable people can value the same domain 3x apart.
- Portfolio values come from the prices you type in. The tool does not fetch market prices, and digital assets rarely have one anyway.
- CAGR assumes a single period. If you added or withdrew money, use a money-weighted return instead.
- The risk score is only as good as your 0-10 inputs, and it does not model correlation between assets.
- Currency is a label, not a conversion. Do not mix currencies in one portfolio CSV.

## Roadmap

- Read prices from a CSV history to chart value over time
- Money-weighted return (IRR) alongside CAGR
- Correlation matrix for the risk score
- Arabic output labels

---

## بالعربي

أدوات حسابية لأصحاب الأصول الرقمية (نطاقات، حسابات سوشيال، مشاريع محتوى، تطبيقات): تقييم أصل من دخله ومضاعفاته، تتبع محفظة من ملف CSV، حساب العائد وCAGR وفترة الاسترداد، وتقييم مخاطر المحفظة بدرجة من 100.

```bash
python3 asset_valuation.py --asset "example.com" --type domain --annual-revenue 12000 --annual-costs 2000
python3 portfolio_tracker.py sample_portfolio.csv
python3 risk_scorer.py --portfolio sample_portfolio.csv --risk sample_risk.csv
python3 make_report.py
```

**تنبيه مهم:** الأداة تعليمية وحسابية فقط، ومش نصيحة استثمارية. مفيش أي توصية بشراء أو بيع أي أصل، والأرقام كلها نتيجة عمليات حسابية على المدخلات اللي بتكتبها بنفسك. استشر مختصًا مرخصًا قبل أي قرار استثماري.

---

## License

MIT. See [LICENSE](LICENSE).
