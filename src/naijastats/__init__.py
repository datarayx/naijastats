"""naijastats: Nigerian statistics as tidy pandas DataFrames.

Quick start
-----------
>>> import naijastats as ns
>>> fx = ns.exchange_rates(currency="US DOLLAR")       # CBN official rates
>>> cpi = ns.inflation(measure="headline")               # NBS monthly inflation
>>> gdp = ns.indicator("gdp_growth", start=2010)          # World Bank series for Nigeria
>>> states = ns.states()                                # 36 states + FCT reference table
"""

from naijastats import datasets
from naijastats._mirror import MirrorDataWarning
from naijastats.cache import StaleCacheWarning, cache_info, clear_cache, set_cache_dir
from naijastats.cbn import exchange_rates, nfem_rates, reserves
from naijastats.dhs import dhs, dhs_indicators
from naijastats.faac import faac, faac_releases
from naijastats.food import food_items, food_prices, food_releases
from naijastats.gdp import gdp, gdp_sectors
from naijastats.monetary import interbank_rates, interest_rates, money_supply
from naijastats.nbs import cpi_releases, inflation, state_inflation
from naijastats.oil import crude_oil
from naijastats.people import jobs, population, poverty
from naijastats.sources import SOURCES, sources
from naijastats.states import states, zones
from naijastats.tools import (
    deflate,
    growth,
    merge_states,
    rebase,
    state_name,
    to_naira,
    to_usd,
)
from naijastats.unicef import unicef, unicef_indicators
from naijastats.website import catalog, load
from naijastats.worldbank import INDICATORS, indicator, list_indicators

__version__ = "0.13.0"

__all__ = [
    "INDICATORS",
    "SOURCES",
    "MirrorDataWarning",
    "StaleCacheWarning",
    "__version__",
    "cache_info",
    "catalog",
    "clear_cache",
    "cpi_releases",
    "crude_oil",
    "datasets",
    "deflate",
    "dhs",
    "dhs_indicators",
    "exchange_rates",
    "faac",
    "faac_releases",
    "food_items",
    "food_prices",
    "food_releases",
    "gdp",
    "gdp_sectors",
    "growth",
    "indicator",
    "inflation",
    "interbank_rates",
    "interest_rates",
    "jobs",
    "list_indicators",
    "load",
    "merge_states",
    "money_supply",
    "nfem_rates",
    "population",
    "poverty",
    "rebase",
    "reserves",
    "set_cache_dir",
    "sources",
    "state_inflation",
    "state_name",
    "states",
    "to_naira",
    "to_usd",
    "unicef",
    "unicef_indicators",
    "zones",
]
