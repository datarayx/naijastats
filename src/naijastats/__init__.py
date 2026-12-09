"""naijastats: Nigerian statistics as tidy pandas DataFrames.

Quick start
-----------
>>> import naijastats as ns
>>> fx = ns.exchange_rates(currency="US DOLLAR")       # CBN official rates
>>> cpi = ns.inflation(measure="headline")               # NBS monthly inflation
>>> gdp = ns.indicator("gdp_growth", start=2010)          # World Bank series for Nigeria
>>> states = ns.states()                                # 36 states + FCT reference table
"""

from naijastats.cbn import exchange_rates
from naijastats.nbs import cpi_releases, inflation, state_inflation
from naijastats.sources import SOURCES, sources
from naijastats.states import states, zones
from naijastats.worldbank import INDICATORS, indicator, list_indicators

__version__ = "0.2.0"

__all__ = [
    "INDICATORS",
    "SOURCES",
    "__version__",
    "cpi_releases",
    "exchange_rates",
    "indicator",
    "inflation",
    "list_indicators",
    "sources",
    "state_inflation",
    "states",
    "zones",
]
