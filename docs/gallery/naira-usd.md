# The naira against the US dollar, 2000–2025

![The naira against the US dollar, 2000–2025](../assets/naira-usd.png)

Between 2000 and 2025 the official annual-average rate moved from about **₦102** to about **₦1,518**
per US dollar, roughly **15 times** weaker. Two policy changes stand out: the move to a more flexible
exchange rate in **2016**, and the **2023** unification of the official exchange-rate windows, after
which the average rate more than doubled between 2023 and 2024.

## The data in one line

```python
import naijastats as ns

fx = ns.indicator("official_exchange_rate", start=2000)
```

## Full code

Requires `pip install naijastats matplotlib`. The script updates itself: it always plots up to the
latest year the World Bank has published.

```python
--8 < --"examples/naira_usd_chart.py"
```

**Source:** World Bank, *Official exchange rate (LCU per US$, period average)*, indicator PA.NUS.FCRF.
