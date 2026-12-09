# Interest rates vs inflation

![Monetary Policy Rate and headline inflation in Nigeria, January 2024 to October 2026](../assets/mpr-inflation.png)

The CBN raised the Monetary Policy Rate from **18.75%** in January 2024 to **27.50%** by November
2024, while headline inflation stayed above 30%. Since February 2025 the MPR has been above
inflation, and by October 2026 inflation was **14.06%** against an MPR of **23.00%**, a gap of
about 9 percentage points. The CBN began cutting in 2025, to 23.00% by September 2026.

!!! warning "The January 2025 drop is partly a change of method"
    NBS rebased the CPI to 2024 = 100 in January 2025. Inflation fell from 34.80% in December
    2024 to 27.61% in January 2025 largely because of the new base and basket, not only because
    prices slowed. Treat the two sides of that line with care.

## The data in two lines

```python
import naijastats as ns

infl = ns.inflation(measure="headline")  # NBS, monthly
mpr = ns.interest_rates("mpr")  # CBN, monthly
```

## Full code

Requires `pip install naijastats matplotlib`. It always plots the latest data.

```python
--8<-- "examples/mpr_inflation_chart.py"
```

**Sources:** Central Bank of Nigeria, *Money Market Indicators* (MPR); National Bureau of
Statistics, *CPI and Inflation Report* (headline inflation).
