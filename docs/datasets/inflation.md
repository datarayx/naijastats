# Inflation (NBS)

Consumer Price Index (CPI) and inflation from the **National Bureau of Statistics**, read directly
from the Excel tables in NBS's monthly CPI release.

```python
import naijastats as ns

ns.inflation()                           # national: headline, food, core, all items less farm produce
ns.inflation(measure="headline", start="2025-01")
ns.state_inflation()                     # all 36 states + FCT, latest month
ns.state_inflation(start="2026-01", end="2026-10", measure="food")
ns.cpi_releases()                        # which monthly releases are available
```

## National inflation: `ns.inflation()`

```python
ns.inflation(measure=None, start=None, end=None)
```

| Argument | Meaning |
|---|---|
| `measure` | `"headline"`, `"food"`, `"core"` or `"all_less_farm"`, or a list. Default: all four. |
| `start`, `end` | Inclusive month bounds, e.g. `"2025-01"`. |

**Output:** one row per month per measure, from **January 2023**.

| column | description |
|---|---|
| `date` | month (first day of the month) |
| `measure` | `headline` (all items), `food`, `core` (all items less farm produce and energy), `all_less_farm` |
| `index` | CPI level (base 2024 = 100) |
| `index_12m_avg` | 12-month average of the index |
| `mom_pct` | month-on-month change (%) |
| `yoy_pct` | year-on-year change (%), the headline "inflation rate" |
| `avg12m_pct` | change in the 12-month average (%) |

The latest NBS release carries the whole series, so this needs **one download**.

## Inflation by state: `ns.state_inflation()`

```python
ns.state_inflation(month=None, start=None, end=None, measure=None)
```

| Argument | Meaning |
|---|---|
| `month` | One release month, e.g. `"2026-10"`. Default: the latest. |
| `start`, `end` | A range of months instead of one `month`. |
| `measure` | `"headline"` (all items) or `"food"`, or both (default). |

**Output:** one row per state per measure per month: `date, state, measure, index, yoy_pct, mom_pct`.
The FCT is named **"Federal Capital Territory"**, so the result joins directly with
[`ns.states()`](states.md) to summarise by geopolitical zone:

```python
latest = ns.state_inflation(measure="headline")
latest.merge(ns.states(), on="state").groupby("zone")["yoy_pct"].mean().round(1)
```

!!! warning "Compare inflation rates, not index levels, across states"
    NBS notes that state indices should not be used for inter-state *price level* comparisons,
    because market baskets differ from state to state. Inflation rates (`yoy_pct`, `mom_pct`) can be
    compared.

Each state month comes from its own NBS release (about 2–3 MB), so a long range takes a little
while the first time. Files are cached for the rest of your Python session.

## Available releases: `ns.cpi_releases()`

Lists each month NBS has published with Excel tables (`month, title, kind, extension, filename,
url, resource_id`). Use `with_tables_only=False` to see every CPI document, including PDF-only
reports.

## Coverage and caveats

- **Base year 2024 = 100.** NBS rebased the CPI in early 2025 (new basket of 934 items, 13 COICOP
  divisions). The national series runs from January 2023 on the new base. Figures published before
  the rebasing (on the 2009 base) are **not** mixed in.
- **State data** are available for every release from **February 2025** (checked daily against NBS).
- Releases before the rebasing (2024 and earlier, on the 2009 base) are excluded automatically.
- Values are exactly as published by NBS; nothing is estimated or filled in.

**Source:** National Bureau of Statistics, *Consumer Price Index and Inflation* (NGA-NBS-CPI),
[NBS Microdata Catalog](https://microdata.nigerianstat.gov.ng/index.php/catalog/154).
