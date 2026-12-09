# Inflation by state, October 2026

![Headline inflation by state, October 2026](../assets/state-inflation.png)

In October 2026, headline inflation was **14.06%** nationally, but it ranged from **6.1%** in
Taraba to **28.7%** in Imo. Sixteen states and the FCT were above the national rate, and twenty
states were below it.

!!! note
    These are inflation *rates* (year-on-year change). NBS advises against comparing state index
    *levels*, because market baskets differ from state to state.

## The data in one line

```python
import naijastats as ns

st = ns.state_inflation(measure="headline")
```

## Full code

Requires `pip install naijastats matplotlib`. It always plots the latest NBS release.

```python
--8 < --"examples/state_inflation_chart.py"
```

**Source:** National Bureau of Statistics, *CPI and Inflation Report*, October 2026, Table 5.
