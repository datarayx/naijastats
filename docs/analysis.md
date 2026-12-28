# Analysis helpers

Small tools for the steps almost every analysis of Nigerian data needs: real terms, rebasing,
growth rates, naira and dollars, and joining tables by state. They work on any pandas table,
not only naijastats output. Each returns a **copy with one new column**; your original numbers
are never changed.

```python
import naijastats as ns

faac = ns.faac(item="total_net", start="2025-01")
faac = ns.deflate(faac)        # value_real: naira at the latest month's prices (NBS CPI)
faac = ns.to_usd(faac)         # value_usd: at CBN's average central rate for each month
faac = ns.merge_states(faac)   # adds capital, zone and ISO code
```

| function | what it does | new column |
|---|---|---|
| `ns.deflate()` | naira in real terms, using the CPI | `value_real` |
| `ns.to_usd()` / `ns.to_naira()` | naira ↔ dollars (or another currency) at CBN rates | `value_usd` / `value_ngn` |
| `ns.rebase()` | re-index so the base period = 100 | `value_index` |
| `ns.growth()` | month-on-month, quarter-on-quarter or year-on-year % | `value_yoy_pct` … |
| `ns.state_name()` | official state names from any spelling | — |
| `ns.merge_states()` | join two tables by state, after cleaning the names | — |

All of them look for the value in a column called `value` and the date in `date`, `month` or
`year`; pass `value=` or `date=` for other names. A pandas Series with a date index works too.

## Real terms: `ns.deflate()`

```python
ns.deflate(data, value="value", date=None, base=None, measure="headline", cpi=None,
           frequency="auto", name=None)
```

`real = value × CPI(base) / CPI(month of the row)`.

- `base`: the prices to express everything in. A month (`"2025-06"`) or a year (`"2024"`,
  the year's average CPI). Default: the latest month of the CPI.
- `frequency`: say whether your rows are `"monthly"`, `"quarterly"` or `"annual"`. Each is matched to
  the CPI of its month, or to the average of its quarter or year. See [annual and quarterly figures](#annual-and-quarterly-figures).
- `measure`: which NBS CPI: `"headline"`, `"food"` or `"core"`. For food prices,
  `measure="food"` is usually the better choice.
- NBS's CPI (base 2024 = 100) starts in **January 2023**. Rows before that are left missing,
  with a warning. For older years, use the World Bank's annual CPI:

```python
budget = ...  # a table with year and value columns, in naira
ns.deflate(budget, cpi=ns.world_bank("cpi"), frequency="annual", base="2024")
```

## Naira and dollars: `ns.to_usd()` and `ns.to_naira()`

```python
ns.to_usd(data, value="value", date=None, currency="USD", rate="central",
          frequency="auto", fx=None)
```

- `frequency="daily"`: the CBN rate of that day; weekends and holidays use the last rate before.
- `frequency="monthly"`: the average rate of the month (of the year, for a `year` column).
- `frequency="quarterly"` and `frequency="annual"`: the average rate of the quarter or year.
- `"auto"` (default) uses monthly when the dates are months, such as FAAC or CPI data.
- Days CBN published with an obvious keying error (`suspect` in `ns.exchange_rates()`) are
  left out.
- `fx=`: your own rates (for example a parallel-market series), as a Series with a date index
  or a table with a `rate` column.

## Annual and quarterly figures

A year's GDP should be converted at the year's average rate. But annual tables are dated 1 January,
which looks the same as a figure for January. So `to_usd()`, `to_naira()` and `deflate()` decide
like this:

- Annual and quarterly tables from `ns.gdp()`, and any table with a `year` column, use the average
  of the whole year or quarter.
- If the dates of **another** table look annual or quarterly, each row is treated as a single month
  and you get a warning. Say what the figures are with `frequency="annual"` or
  `frequency="quarterly"`. A single row can't be recognised, so always say so there.
- You are also warned if the rates or the CPI cover only part of a year or quarter.

```python
gdp = ns.gdp("gdp", prices="nominal")
ns.to_usd(gdp)                      # each year at its own average rate
ns.to_usd(my_table, frequency="annual")   # your own annual table, dated 1 January
```

If you combine or reshape a table from `ns.gdp()`, pandas may drop the note that says it is annual,
so pass `frequency=` yourself.

## Rebasing: `ns.rebase()`

```python
inf = ns.state_inflation(start="2025-01")
ns.rebase(inf, value="cpi", by=["state", "measure"], base="2025-01")
```

`by=` names the columns that tell separate series apart in a long table; each series is rebased
on its own. Without it, naijastats stops and suggests the columns, rather than mixing series.

## Growth rates: `ns.growth()`

```python
ns.growth(faac, kind="yoy", by="state")   # also "mom" and "qoq"
```

Rows are matched **by date, not by position**: if a month is missing, its growth rate is left
missing instead of being compared with the wrong month.

## States: `ns.state_name()` and `ns.merge_states()`

```python
ns.state_name(["NASSARAWA", "FCT Abuja", "Akwa-Ibom", "Kano State"])
# Nasarawa, Federal Capital Territory, Akwa Ibom, Kano

stunting = ns.dhs("stunting", level="state", survey="NG2024DHS")
faac = ns.faac(item="total_net")
ns.merge_states(stunting, faac)
```

`merge_states()` warns about names that are not states (such as "Soku" in FAAC) and states that
found no match, so nothing is dropped silently. With one table, it adds `capital`, `zone` and
`iso_code` from `ns.states()`.

## Example: FAAC per state in real terms and dollars

```python
faac = ns.faac(item="total_net", start="2025-01")
faac = faac[faac["state"] != "Soku"]
faac = ns.to_usd(ns.deflate(faac, base="2025-01"))
faac["real_bn"] = faac["value_real"] / 1e9
faac.pivot_table(index="date", columns="state", values="real_bn").sum(axis=1).plot(
    title="FAAC to the states, ₦ billion at January 2025 prices")
```
