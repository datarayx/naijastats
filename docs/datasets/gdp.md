# GDP by sector (CBN)

Gross domestic product for about 55 economic activities, real and nominal, from the **Central
Bank of Nigeria**'s statistics pages, which carry the NBS national accounts.

```python
import naijastats as ns

ns.gdp("gdp")  # real GDP, annual, 1981-2024 (billions of naira, 2010 prices)
ns.gdp(["agriculture", "industry", "services"], start=2010, wide=True)
ns.gdp("crude_petroleum_and_natural_gas", frequency="quarterly")  # oil, quarterly from 2010
ns.gdp("gdp", prices="nominal")  # current prices
ns.gdp_sectors()  # every sector and what it is part of
```

## `ns.gdp()`

```python
ns.gdp(sector=None, prices="real", frequency="annual", start=None, end=None, wide=False)
```

| Argument | Meaning |
|---|---|
| `sector` | A sector name or a list (see below). Default: all 57. |
| `prices` | `"real"` (constant 2010 prices) or `"nominal"` (current prices). |
| `frequency` | `"annual"` (from **1981**) or `"quarterly"` (from **2010**). |
| `start`, `end` | Years such as `2000`, or dates such as `"2015-01"`. |
| `wide` | `True` returns one column per sector. |

**Output:** `date, sector, parent, value`, with `value` in **billions of naira**. `date` is the
first day of the year or quarter. `parent` is the sector each one belongs to, so you can add up
or drill down.

## Sectors

`ns.gdp_sectors()` lists all 57 with their parent and level. The structure:

- `gdp`: GDP at market prices = `gdp_basic_prices` + `net_taxes_on_products`
- `gdp_basic_prices` = `agriculture` + `industry` + `services`
    - `agriculture`: `crop_production`, `livestock`, `forestry`, `fishing`
    - `industry`: `mining_and_quarrying` (incl. `crude_petroleum_and_natural_gas`),
      `manufacturing` (13 activities, e.g. `cement`, `food_beverage_and_tobacco`, `oil_refining`),
      `electricity_gas_steam_and_air_con`, `water_supply_sewage_waste`, `construction`
    - `services`: `trade`, `information_and_communication` (incl.
      `telecommunications_and_information_services`), `finance_and_insurance`, `real_estate`,
      `transportation_and_storage`, `public_administration`, `education` and 6 more

Children add up to their parent and quarters add up to the year, within rounding. The daily
data check confirms this against the live feed.

## Example: oil's share of the economy

```python
g = ns.gdp(["crude_petroleum_and_natural_gas", "gdp"], prices="nominal", wide=True)
(g["crude_petroleum_and_natural_gas"] / g["gdp"] * 100).round(1)
```

## Coverage and caveats

- **Base year 2010.** These are the NBS national accounts on the 2010 base, which CBN publishes to
  **2024**. NBS rebased GDP to **2019** prices in 2025 and publishes newer quarters on that base;
  those are not in this feed yet, and the two bases should not be joined without care.
- Figures before 2010 are NBS's back-cast of the 2010-base series.

**Source:** Central Bank of Nigeria, [GDP – Real](https://www.cbn.gov.ng/rates/RealGDP.html) and
[GDP – Nominal](https://www.cbn.gov.ng/rates/NominalGDP.html), from NBS national accounts.
