# States and zones

Reference table of Nigeria's **36 states and the Federal Capital Territory**, bundled with the package
(works offline).

```python
ns.states(zone=None)   # 37 rows; optionally filter to one zone
ns.zones()             # the six geopolitical zones with state counts
```

## Output of `states()`

| column | description |
|---|---|
| `state` | state name (FCT as "Federal Capital Territory") |
| `capital` | state capital |
| `zone` | geopolitical zone |
| `iso_code` | ISO 3166-2 code, e.g. `NG-LA` |

## Zones

| zone | states |
|---|---|
| North Central | 7 (including FCT) |
| North East | 6 |
| North West | 7 |
| South East | 5 |
| South South | 6 |
| South West | 6 |

## Typical use

Join to any state-level data to summarise by zone:

```python
import pandas as pd
import naijastats as ns

my_data = pd.DataFrame({"state": ["Lagos", "Kano", "Rivers"], "value": [10, 20, 30]})
my_data.merge(ns.states(), on="state").groupby("zone")["value"].mean()
```

!!! tip "Need LGAs, wards or constituencies?"
    Use [naija-data](https://pypi.org/project/naija-data/), which covers all 774 LGAs and 8,809 wards.
    The two packages work well together.
