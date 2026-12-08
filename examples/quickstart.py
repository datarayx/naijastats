"""naijadata quick start: run with `python examples/quickstart.py`."""

import naijadata as nd

print("Latest CBN official rates (US dollar):")
usd = nd.exchange_rates(currency="USD")
print(usd.tail(5).to_string(index=False))

print("\nNigeria inflation, consumer prices (annual %), World Bank:")
cpi = nd.indicator("inflation", start=2015)
print(cpi[["year", "value"]].to_string(index=False))

print("\nNigeria vs Ghana: GDP growth (annual %), last 5 years:")
ng = nd.indicator("gdp_growth", start=2019).set_index("year")["value"].rename("Nigeria")
gh = nd.indicator("gdp_growth", start=2019, country="GHA").set_index("year")["value"].rename("Ghana")
print(ng.to_frame().join(gh).tail(5).round(2))

print("\nStates in the South South zone:")
print(nd.states(zone="South South")[["state", "capital"]].to_string(index=False))
