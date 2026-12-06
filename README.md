# Yubi challenge · High-Precision Bond Pricing Engine

Run the end-to-end sample from this directory with CPython 3.13.2. All dependencies are in the standard library.

```sh
python -m src.cli
```

The two JSON lines show a par bond with observed demand and a negative-yield bond whose final payment moves past a holiday. The first dirty price rounds to 100.00 and demand elasticity is −1. The second dirty price rounds to 1063.45. Prices are currency amounts for the supplied face. Round once at the reporting boundary.

## Input and output

Copy a line from sample.jsonl and edit its terms. Run `python -m src.cli quotes.jsonl` or pipe records into `python -m src.cli -`. Each output line carries the one-based input line number. A malformed record produces an error record, processing continues, and the process exits with status 1.

| Field | Meaning |
|---|---|
| issue, maturity, settlement | ISO dates, settlement on or after issue |
| face, coupon, yield | Integer or quoted decimal. Rates are annual fractions. Yield compounds at coupon frequency. |
| frequency | 1, 2, 4 or 12 payments per year |
| basis | ACT/360, ACT/365F or European 30E/360 coupon accrual |
| eom, roll, holidays | Optional month-end anchor, following/unadjusted payment roll, ISO holiday list. Defaults are false, unadjusted and empty. |
| demand | Optional pair of observed [price, quantity] pairs on a common unit basis |

The CLI parses each line, retrieves an immutable schedule, discounts each remaining cash flow, and returns dirty price, accrued interest, clean price and payment-level evidence. Calendars use Saturday/Sunday weekends. The first coupon can be short. Accrual dates remain unadjusted. The holder receives payments strictly after settlement, including delayed coupons. Full interest on an earned but unpaid coupon remains accrued until payment. Ex-coupon periods, floating rates, embedded options and curve bootstrapping are outside this model.

## Verification

```sh
python -m unittest discover -s tests -v
python benchmark.py 10000
```

The benchmark uses a warm schedule and changes yields. It times the pricing API without file I/O or payment-level serialization. Day-count reference: https://strata.opengamma.io/day_counts/

For a container run, build with `docker build -t yubi-pricer .` and execute `docker run --rm yubi-pricer`. The project pins the Python patch version and uses no pip packages. The container tag can receive OS-layer rebuilds.
