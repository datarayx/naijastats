"""naijadata: Nigerian statistics as tidy pandas DataFrames.

Quick start
-----------
>>> import naijadata as nd
>>> fx = nd.exchange_rates(currency="US DOLLAR")       # CBN official rates
>>> cpi = nd.indicator("inflation", start=2010)         # World Bank series for Nigeria
>>> states = nd.states()                                # 36 states + FCT reference table
"""

from naijadata.cbn import exchange_rates
from naijadata.states import states, zones
from naijadata.worldbank import INDICATORS, indicator, list_indicators

__version__ = "0.1.0"

__all__ = [
    "INDICATORS",
    "__version__",
    "exchange_rates",
    "indicator",
    "list_indicators",
    "states",
    "zones",
]
