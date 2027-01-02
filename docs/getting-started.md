# Getting started

## Install

naijastats needs Python 3.10 or newer.

```bash
pip install naijastats
```

In a Jupyter or Google Colab notebook, use `!pip install naijastats`.

## Your first data

```python
import naijastats as ns

# Official CBN rates for the US dollar, one row per day
usd = ns.exchange_rates("USD")
usd.tail()
```

```text
         date   currency    buying    central   selling
...  2026-11-17  US DOLLAR  1354.8036  1355.3036  1355.8036
...  2026-11-18  US DOLLAR  1362.2331  1362.7331  1363.2331
```

Several currencies side by side, one column each:

```python
ns.exchange_rates(["USD", "GBP", "EUR"], wide=True, rate="central")
```

Annual inflation for Nigeria from the World Bank:

```python
cpi = ns.world_bank("inflation", start=2010)
cpi[["year", "value"]]
```

Compare with a peer country by passing its ISO3 code:

```python
ghana = ns.world_bank("inflation", start=2010, country="GHA")
```

## Everything is a pandas DataFrame

So the usual tools just work:

```python
cpi.plot(x="year", y="value", title="Nigeria inflation (%)")  # chart
cpi.to_csv("nigeria_inflation.csv", index=False)  # Excel / R / Stata
cpi.to_stata("nigeria_inflation.dta")  # Stata directly
```

## Check where the data come from

```python
ns.sources()
```

Lists every dataset with its publisher, URL, licence and status. Please cite the original
publisher in your work; see [Cite naijastats](cite.md).

Each table also carries the details of its own source:

```python
df = ns.inflation()
df.attrs["publisher"]  # 'National Bureau of Statistics (NBS)'
df.attrs["retrieved"]  # the day it was downloaded, such as '2027-01-02'
```

| `df.attrs` | What it holds |
|---|---|
| `title`, `publisher`, `source_url`, `terms` | What the data is, who published it, where, and how to cite it |
| `retrieved` | The day the figures were downloaded (UTC). For several files or a cached copy, the oldest. `None` for tables that come with naijastats, such as `ns.jobs()` |
| `release` | The publisher's release or report, for NBS tables. Several are separated by `; ` |
| `backup` | Only if the [NBS backup](offline.md#when-the-nbs-website-is-down) was used: when it was taken |

`ns.to_usd()`, `ns.deflate()` and the other tools keep these details. pandas can drop them when you join
tables from different sources, and a CSV file does not store them, so note them before you export.

## When something goes wrong

naijastats raises `ns.NaijaDataError` with a clear message when a source
can't be reached or returns something unexpected. You can catch it:

```python
try:
    df = ns.inflation()
except ns.NaijaDataError as err:
    print("No data today:", err)
```

Publishers' websites sometimes go down; try again
later, and if it persists please [open an issue](https://github.com/datarayx/naijastats/issues).
