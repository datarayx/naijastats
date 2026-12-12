# GDP by sector

Gross domestic product for 46 economic activities and their groups, real and nominal, in
**billions of naira**. Two official series are available:

| `base` | Publisher | Annual | Quarterly |
|---|---|---|---|
| `"2019"` (default) | National Bureau of Statistics, current national accounts (rebased in 2025) | 2019 onwards | Q1 2023 onwards |
| `"2010"` | Previous NBS series, as published by the Central Bank of Nigeria | 1981–2024 | 2010–2024 |

```python
import naijastats as ns

ns.gdp("gdp")  # real GDP, annual, 2019 base (2019 prices)
ns.gdp(["agriculture", "industry", "services"], prices="nominal", wide=True)
ns.gdp("crude_petroleum_and_natural_gas", frequency="quarterly")  # oil, quarterly from 2023
ns.gdp("gdp", base=2010)  # the long 2010-base series, 1981-2024
ns.gdp_sectors()  # every sector and what it is part of
```

!!! warning "Do not join the two bases"
    Rebasing changes how GDP is measured (new activities, new weights, new price year). NBS's
    2019-base GDP for 2024 is about ₦373 trillion at current prices against about ₦277 trillion on
    the 2010 base. Use one base for any series you analyse.

## `ns.gdp()`

```python
ns.gdp(sector=None, prices="real", frequency="annual", start=None, end=None, wide=False, base="2019")
```

| Argument | Meaning |
|---|---|
| `sector` | A sector name or a list (see below). Default: all 57. |
| `prices` | `"real"` (constant prices of the base year) or `"nominal"` (current prices). |
| `frequency` | `"annual"` or `"quarterly"`. |
| `start`, `end` | Years such as `2020`, or dates such as `"2024-01"`. |
| `wide` | `True` returns one column per sector. |
| `base` | `"2019"` (default) or `"2010"`, see above. |

**Output:** `date, sector, parent, value`, with `value` in **billions of naira**. `date` is the
first day of the year or quarter. `parent` is the sector each one belongs to.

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

Children add up to their parent within rounding; the daily data check confirms this.

## Example: oil's share of the economy

```python
g = ns.gdp(["crude_petroleum_and_natural_gas", "gdp"], prices="nominal", wide=True)
(g["crude_petroleum_and_natural_gas"] / g["gdp"] * 100).round(1)
```

## How the 2019-base series is built

NBS publishes each quarter's GDP as a report with Excel tables, but each release covers only
about the last three years. naijastats combines:

- the **GDP Rebasing 2025 Tables** (annual 2019–2024),
- the **first rebased quarterly release** (Q1 2025, which goes back to Q1 2023), and
- the **latest quarterly release**, plus any release in between if a quarter would otherwise be
  missing.

Where releases overlap, the **newest release wins**, so revisions are picked up. NBS publishes
values in millions of naira; naijastats divides by 1,000. NBS's tables leave the group rows
(agriculture, manufacturing, industry, services, ...) blank, so naijastats adds them up from
their activities; their sum matches NBS's own total for GDP at basic prices. Quarterly figures for
2019–2022 on the 2019 base have not been published in Excel, so the quarterly series starts in 2023.

## Coverage and caveats

- **2019 base:** the current official series. Quarterly from Q1 2023, annual from 2019.
- **2010 base:** CBN's copy of the previous series, to 2024; figures before 2010 are NBS's
  back-cast. Useful for long history; not comparable in level with the 2019 base.

**Sources:** National Bureau of Statistics, [Gross Domestic Product](https://microdata.nigerianstat.gov.ng/index.php/catalog/147)
(NBS Microdata Catalog); Central Bank of Nigeria, [GDP – Real](https://www.cbn.gov.ng/rates/RealGDP.html)
and [GDP – Nominal](https://www.cbn.gov.ng/rates/NominalGDP.html).
