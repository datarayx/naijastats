# Child stunting by state

![Child stunting by state, 2024 DHS: northern states in orange, southern states in blue](../assets/stunting-states.png)

A child is stunted when they are too short for their age. It reflects years of poor nutrition and
repeated illness, and it affects health and learning for life. Nationally, 39.5% of children under
five were stunted in the 2024 Demographic and Health Survey.

The national figure hides a sharp divide. In the median northern state, 46% of children are stunted;
in the median southern state, 20%. Katsina (64.6%), Zamfara (64.2%) and Bauchi (61.7%) are the
highest, about five times Rivers (12.3%), Anambra (12.9%) and Edo (13.6%). Only two northern
states, Benue (25.3%) and the FCT (16.3%), fall within the southern range.

**Why 2024 and not 2025?** The 2025 DHS is newer, but its published nutrition figures for Imo are
0–0.8% (stunting, wasting and underweight), against about 17% stunting in 2013, 2018 and 2024. That
looks like a data problem for that state, so this chart uses 2024. naijastats returns the 2025
figures as published; check the DHS final report before using them.

State estimates come from a few hundred children each (146–439 in 2025), so small differences
between states are not meaningful.

## The data in two lines

```python
import naijastats as ns

stunting = ns.dhs("stunting", level="state")  # every DHS with state figures (2013-2025)
stunting[stunting["survey"] == "NG2024DHS"]
```

## Full code

Requires `pip install naijastats matplotlib`.

```python
--8<-- "examples/stunting_states_chart.py"
```

**Source:** ICF. The DHS Program STATcompiler / Indicator Data API, funded by USAID.
[See the citation the DHS Program asks for](../datasets/dhs.md#citation-required-by-the-dhs-program).
