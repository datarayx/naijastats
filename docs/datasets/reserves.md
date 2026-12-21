# External reserves (CBN)

Nigeria's foreign exchange reserves, from the **Central Bank of Nigeria**, every business day
since April 2006.

```python
import naijastats as ns

ns.reserves()  # daily, all of it
ns.reserves(start="2024-01")
ns.reserves(frequency="monthly")  # last good day of each month
```

## `ns.reserves()`

```python
ns.reserves(start=None, end=None, frequency="daily")
```

Returns `date, gross, liquid, blocked, suspect`, in **billions of US dollars**.

| column | meaning |
|---|---|
| `gross` | gross external reserves |
| `liquid` | the part available for use |
| `blocked` | the part not available (where CBN reports it) |
| `suspect` | the day looks like a keying error |

## How the daily feed is tidied

naijastats never changes a published number, but:

- when CBN lists a date twice, its later entry is kept (30 dates);
- `suspect` is `True` where a value is more than 30% away from the median of the surrounding
  week. Only **20 November 2007** is flagged (gross reserves of $509bn, about ten times the days
  around it);
- `frequency="monthly"` takes the last day of each month that is not suspect, dated the first of
  the month.

**Source:** Central Bank of Nigeria, [External Reserves](https://www.cbn.gov.ng/IntOps/Reserve.html).
