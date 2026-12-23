# Tables from the website

The [NaijaStats website](https://naijastats.datarayx.tech) checks each publisher several times a day and keeps
the results as tables. `ns.load()` opens any of them.

```python
import naijastats as ns

ns.catalog()                          # every table, its publisher and its dates
bills = ns.load("treasury_bills")     # treasury bill rates (CBN)
lines = ns.load("telecoms")           # phone lines by network (NCC)
petrol = ns.load("fuel_prices")       # petrol and cooking gas in eight cities (NMDPRA)
councils = ns.load("faac_lgc_2019")   # FAAC to each council since July 2019 (OAGF)
```

`df.attrs` holds the publisher and source address. Please cite the publisher.

## Which should I use?

- `ns.load()` is quick and covers data that has no function of its own.
- Functions such as `ns.inflation()` and `ns.faac()` read the publisher directly and give you more options.

Both work with [the disk cache](offline.md).

