"""naijastats quick start: run with `python examples/quickstart.py`."""

import naijastats as ns

print("Latest CBN official rates (US dollar):")
usd = ns.exchange_rates(currency="USD")
print(usd.tail(5).to_string(index=False))

print("\nNigeria inflation, consumer prices (annual %), World Bank:")
cpi = ns.world_bank("inflation", start=2015)
print(cpi[["year", "value"]].to_string(index=False))

print("\nNigeria vs Ghana: GDP growth (annual %), last 5 years:")
ng = ns.world_bank("gdp_growth", start=2019).set_index("year")["value"].rename("Nigeria")
gh = (
    ns.world_bank("gdp_growth", start=2019, country="GHA")
    .set_index("year")["value"]
    .rename("Ghana")
)
print(ng.to_frame().join(gh).tail(5).round(2))

print("\nStates in the South South zone:")
print(ns.states(zone="South South")[["state", "capital"]].to_string(index=False))
