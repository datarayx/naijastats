# Federation Account allocations (FAAC)

What each state government and each of the 774 local government councils receives from the
Federation Account every month, from the allocation tables the **Office of the Accountant
General of the Federation** publishes and the **National Bureau of Statistics** hosts
(NBS catalog 156).

```python
import naijastats as ns

ns.faac()  # latest month, every state, every item
ns.faac(item="total_net", start="2025-01")  # what each state received each month
ns.faac("Kano", level="lgc", item="total_net")  # Kano's 44 councils, latest month
ns.faac(start="2025-01", wide=True)  # one column per item
ns.faac_releases()  # the NBS files behind the data
```

## `ns.faac()`

```python
ns.faac(state=None, level="state", item=None, start=None, end=None, wide=False)
```

Returns `date, shared, state, [lgc,] item, label, value`.

| column | meaning |
|---|---|
| `date` | the month the revenue was earned (its first day) |
| `shared` | the month FAAC shared it (usually the next month) |
| `state` | state name as in `ns.states()` |
| `lgc` | council name (`level="lgc"` only) |
| `item` | a short, stable name for the column (see below) |
| `label` | the column heading exactly as published |
| `value` | naira |

With no `start`, you get the latest month only. Each month is a separate NBS file of 2–14 MB, so
a long range is slow the first time; use `ns.set_cache_dir()` to keep the files.

### Items

| item | meaning |
|---|---|
| `statutory` | gross statutory allocation |
| `derivation` | 13% derivation (oil-producing states) |
| `statutory_gross`, `statutory_net` | statutory allocation before and after deductions |
| `deduction_external_debt`, `deduction_ispo`, `deduction_other` | deductions at source |
| `vat_gross`, `vat_deduction`, `vat_net` | value added tax |
| `ecology_gross`, `ecology_transfer`, `ecology_net` | ecological fund |
| `total_gross` | total before deductions |
| `total_net` | **what the state or council actually received** |

Some months add items such as `exchange_gain`, `augmentation`, `emtl` (electronic money transfer
levy) and `solid_minerals`. A heading naijastats does not recognise keeps a name made from the
heading (for example `others`), so nothing is dropped.

## Things to know

- **Checked against the published totals.** For every month on NBS, the states' `total_net`
  adds up exactly to the table's printed total, and the council table has all 774 councils with
  the right number in each state.
- **The FCT** appears in the state table in only some months; its six area councils are always
  in the council table.
- **"Soku"** appears as an extra row in July and August 2024 (the Soku oil field allocation). It
  is kept as published, so leave it out when you sum or rank states.
- **No September 2024 revenue month** is on NBS.
- In the council table for October 2024, NBS's title names the wrong month; naijastats dates it
  from the state table in the same file.

## Example: what each state received in the latest month

```python
latest = ns.faac(item="total_net")
latest = latest[latest["state"] != "Soku"]
(latest.set_index("state")["value"] / 1e9).sort_values().plot.barh(figsize=(7, 9))
```

**Source:** National Bureau of Statistics,
[FAAC disbursements](https://microdata.nigerianstat.gov.ng/index.php/catalog/156/related-materials),
from the Office of the Accountant General of the Federation.
