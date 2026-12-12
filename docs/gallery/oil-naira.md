# Oil and the naira

![Oil price, Nigeria's oil production and the naira-dollar rate, 2006-2026](../assets/oil-naira.png)

Oil earns most of Nigeria's foreign exchange, so when oil prices crash, dollars become scarce and
the naira weakens. Each of the three crashes since 2006 (shaded) was followed by a weaker official
rate: from about ₦117 to ₦147 per dollar after 2008, ₦156 to ₦253 after the 2014–16 slump, and
₦306 to ₦356 in 2020.

The largest move had a different cause. In 2023–24 the naira went from about ₦460 to over ₦1,500
per dollar while oil was around $80–85 a barrel. That was the exchange-rate reform, which let the
official rate move towards the market rate. The middle panel adds a further part of the story:
Nigeria's oil production fell from about 2.4 million barrels a day in the early 2010s to around
1 million in 2022, before recovering to about 1.5 million.

## The data in two lines

```python
import naijastats as ns

oil = ns.crude_oil()  # Bonny Light price, production, exports (CBN, monthly)
usd = ns.exchange_rates("USD", start="2006-01-01")  # official rate, daily (CBN)
```

## Full code

Requires `pip install naijastats matplotlib`. It always plots the latest data.

```python
--8<-- "examples/oil_naira_chart.py"
```

**Source:** Central Bank of Nigeria, *Crude Oil Price* and *Exchange Rates*.
