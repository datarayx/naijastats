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
ns.exchange_rates(["USD", "GBP", "EUR"], wide=True, value="central")
```

Annual inflation for Nigeria from the World Bank:

```python
cpi = ns.indicator("inflation", start=2010)
cpi[["year", "value"]]
```

Compare with a peer country by passing its ISO3 code:

```python
ghana = ns.indicator("inflation", start=2010, country="GHA")
```

## Everything is a pandas DataFrame

So the usual tools just work:

```python
cpi.plot(x="year", y="value", title="Nigeria inflation (%)")   # chart
cpi.to_csv("nigeria_inflation.csv", index=False)                 # Excel / R / Stata
cpi.to_stata("nigeria_inflation.dta")                             # Stata directly
```

## Check where the data come from

```python
ns.sources()
```

Lists every dataset with its publisher, URL, licence and status. Please cite the original
publisher in your work; see [Cite naijastats](cite.md).

## When something goes wrong

naijastats raises `NaijaDataError` (from `naijastats._http`) with a clear message when a source
can't be reached or returns something unexpected. Publishers' websites sometimes go down; try again
later, and if it persists please [open an issue](https://github.com/datarayx/naijastats/issues).
