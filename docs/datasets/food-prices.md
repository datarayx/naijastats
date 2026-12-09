# Food prices (NBS)

Average retail prices of about 42 food items from the **National Bureau of Statistics**
*Selected Food Price Watch*, read directly from the Excel tables in each monthly release.

```python
import naijastats as ns

ns.food_prices()  # latest month: all items, national
ns.food_prices(item="rice")  # every item whose name contains "rice"
ns.food_prices(item=["garri", "yam"], start="2025-01")  # history
ns.food_prices(level="zone")  # average price in each geopolitical zone
ns.food_items()  # the items covered, with their latest price
ns.food_releases()  # which monthly releases are available
```

## `ns.food_prices()`

```python
ns.food_prices(item=None, start=None, end=None, level="national")
```

| Argument | Meaning |
|---|---|
| `item` | Text to match in item names (case-insensitive), or a list. Default: all items. |
| `start`, `end` | Inclusive month bounds, e.g. `"2025-06"`. Default: the latest month only. |
| `level` | `"national"` (default) or `"zone"`. |

**National output:** one row per item per month.

| column | description |
|---|---|
| `date` | month (first day of the month) |
| `item` | food item and quantity, as NBS names it (e.g. `Beans Brown`, `Agric hen eggs, (a Crate of 30 pieces)`) |
| `price` | national average price (₦) |
| `mom_pct` | month-on-month change (%) |
| `yoy_pct` | year-on-year change (%) |
| `highest_state`, `highest_price` | the state with the highest average price, and that price |
| `lowest_state`, `lowest_price` | the state with the lowest average price, and that price |

**Zone output:** `date, item, zone, price` for the six geopolitical zones. Zone names match
[`ns.states()`](states.md), and the FCT is named "Federal Capital Territory" as everywhere in
naijastats.

## What it covers

- **Months:** releases that include Excel tables, from late 2024. NBS publishes the Food Price
  Watch some months after the reference month, so the latest month here is usually behind the
  latest CPI release.
- **Geography:** national averages, six zones, and the highest- and lowest-priced state for each
  item. The NBS Excel tables do **not** include every state's price for every item; that detail
  appears only as charts in the PDF report, so it is not included.
- **Item names:** NBS changed its item list in January 2025. November and December 2024 use the
  older, more detailed names (e.g. `Beans brown,sold loose`); from January 2025 the names are
  shorter (e.g. `Beans Brown`). naijastats keeps NBS's names as published, so match on a short
  word such as `item="beans brown"` when you need a series across the change.
- **Units:** prices are in naira for the quantity in the item name where NBS states one. Where it
  doesn't, check the NBS report before comparing items with each other.
- **Downloads:** each release is a separate NBS file (about 5 MB). The latest month needs one
  download; a year of history needs about twelve, cached for the rest of your session.

## Example: how much has a crate of eggs moved?

```python
eggs = ns.food_prices(item="crate", start="2025-01")
eggs[["date", "price", "mom_pct"]]
```

## Source

NBS Microdata Catalog, *Selected Food Price Watch* (NGA-NBS-FOODPW):
<https://microdata.nigerianstat.gov.ng/index.php/catalog/162>. Please cite NBS when you use
these figures; see [Cite](../cite.md).
