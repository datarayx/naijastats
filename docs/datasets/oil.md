# Crude oil (CBN)

Nigeria's crude oil price, production and exports from the **Central Bank of Nigeria**.

```python
import naijastats as ns

ns.crude_oil()  # monthly from Jan 2006: price, production, exports
ns.crude_oil(start="2020-01")
ns.crude_oil(frequency="daily")  # daily Bonny Light price from Oct 2009
```

## `ns.crude_oil()`

```python
ns.crude_oil(start=None, end=None, frequency="monthly")
```

**Monthly** (from January 2006): `date, price, production, exports`.
**Daily** (from October 2009, price only): `date, price, suspect`.

| column | meaning | unit |
|---|---|---|
| `price` | Bonny Light crude oil price | US$ per barrel |
| `production` | Nigeria's crude oil production | million barrels per day |
| `exports` | Nigeria's crude oil exports | million barrels per day |
| `suspect` | daily only: price looks like a keying error | True / False |

## How the daily feed is tidied

naijastats never changes a published price, but:

- when CBN lists a day twice with different prices (3 days), its later entry is kept;
- `suspect` is `True` where a price is more than 50% away from the median of the surrounding
  week, for example **$28.11 on 28 December 2022** among days at about $82. The April 2020 crash
  (prices of $11–15) is not flagged because prices fell over several weeks; the one exception is
  **21 April 2020 ($7.15)**, the week oil prices briefly collapsed worldwide, which may be genuine.

## Example: oil price and production together

```python
oil = ns.crude_oil(start="2014-01").set_index("date")
oil[["price", "production"]].plot(subplots=True, figsize=(9, 5))
```

**Source:** Central Bank of Nigeria, [Crude Oil Price](https://www.cbn.gov.ng/rates/crudeoil.html)
and [Daily Crude Oil Price](https://www.cbn.gov.ng/rates/DailyCrude.html).
