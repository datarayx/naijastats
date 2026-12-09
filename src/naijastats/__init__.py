"""naijastats: Nigerian statistics as tidy pandas DataFrames.

Quick start
-----------
>>> import naijastats as ns
>>> fx = ns.exchange_rates(currency="US DOLLAR")       # CBN official rates
>>> cpi = ns.indicator("inflation", start=2010)         # World Bank series for Nigeria
>>> states = ns.states()                                # 36 states + FCT reference table
"""

from naijastats.cbn import exchange_rates
from naijastats.sources import SOURCES, sources
from naijastats.states import states, zones
from naijastats.worldbank import INDICATORS, indicator, list_indicators

__version__ = "0.1.1"

__all__ = [
    "INDICATORS",
    "SOURCES",
    "__version__",
    "exchange_rates",
    "indicator",
    "list_indicators",
    "sources",
    "states",
    "zones",
]
