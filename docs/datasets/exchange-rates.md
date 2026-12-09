# Exchange rates (CBN)

Official exchange rates published daily by the **Central Bank of Nigeria**, in naira per unit of
foreign currency.

```python
ns.exchange_rates(currency=None, start=None, end=None, wide=False, value="central")
```

| Argument | Meaning |
|---|---|
| `currency` | CBN label (`"US DOLLAR"`) or ISO code (`"USD"`), or a list. Default: all currencies. |
| `start`, `end` | Inclusive date bounds, e.g. `"2026-11-01"`. |
| `wide` | `True` returns one column per currency, dates as the index. |
| `value` | Which rate to use when `wide=True`: `"buying"`, `"central"` or `"selling"`. |

## Output

Long format, one row per currency per day:

| column | type | description |
|---|---|---|
| `date` | datetime | rate date |
| `currency` | str | CBN currency label, upper case |
| `buying` | float | CBN buying rate (₦ per unit) |
| `central` | float | CBN central rate (₦ per unit) |
| `selling` | float | CBN selling rate (₦ per unit) |

## Currency codes

| ISO code | CBN label |
|---|---|
| USD | US DOLLAR |
| GBP | POUNDS STERLING |
| EUR | EURO |
| CHF | SWISS FRANC |
| JPY | YEN |
| CNY | YUAN/RENMINBI |
| ZAR | SOUTH AFRICAN RAND |
| SAR | RIYAL |
| AED | UAE DIRHAM |
| DKK | DANISH KRONA |
| XOF | CFA |

CBN also publishes SDR and WAUA (the African Development Bank unit of account); use those labels directly.

## Coverage and caveats

- The CBN feed returns a **recent window** (about the last six weeks). For long historical series, use
  `ns.indicator("official_exchange_rate")` (annual averages from the World Bank). A full CBN archive is
  [on the roadmap](https://github.com/datarayx/naijastats/blob/main/ROADMAP.md).
- These are **official** rates, not parallel-market rates.
- Duplicate rows that sometimes appear in the feed are removed.

**Source:** Central Bank of Nigeria, [Exchange Rates](https://www.cbn.gov.ng/rates/ExchRateByCurrency.html).
