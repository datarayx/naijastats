# Can children read? By state

![Share of children aged 7-14 who can read a simple text, by state, MICS 2021: northern states in orange, southern states in blue](../assets/reading-states.png)

In the 2021 Multiple Indicator Cluster Survey (MICS), children aged 7–14 were asked to read a short
passage and answer questions about it, at the level of a second-grade reader. The share who could
do so varies more than almost any other statistic in Nigeria. It is 87% in Lagos and 2% in Jigawa.

The North–South divide is stark. In the median southern state, 41% of children can read; in the
median northern state, 11%. In seven northern states, fewer than one child in ten can read. The FCT (46%) and Kwara (38%) are the exceptions in the North. Cross River (20%) is the
lowest-scoring state in the South.

Each state estimate comes from a sample of a few hundred children, so the published 95%
confidence intervals are wide: Kano's 9.6% could be anywhere from about 6% to 16%. The gap
between North and South is far larger than that uncertainty.

## The data in two lines

```python
import naijastats as ns

reading = ns.unicef("foundational_reading", level="state")  # MICS 2021, 36 states + FCT
ns.unicef("foundational_numeracy", level="state", sex="all")  # maths, girls and boys
```

## Full code

Requires `pip install naijastats matplotlib`.

```python
--8<-- "examples/reading_states_chart.py"
```

**Source:** National Bureau of Statistics and UNICEF, *Multiple Indicator Cluster Survey 2021*,
foundational learning skills module, via the [UNICEF Data Warehouse](../datasets/unicef.md)
(CC BY 3.0 IGO).
