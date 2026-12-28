"""naijastats: Nigerian statistics as tidy pandas DataFrames.

Quick start
-----------
>>> import naijastats as ns
>>> fx = ns.exchange_rates(currency="US DOLLAR")       # CBN official rates
>>> cpi = ns.inflation(measure="headline")               # NBS monthly inflation
>>> gdp = ns.world_bank("gdp_growth", start=2010)         # World Bank series for Nigeria
>>> states = ns.states()                                # 36 states + FCT reference table
"""

from naijastats import datasets
from naijastats._http import NaijaDataError
from naijastats._mirror import MirrorDataWarning
from naijastats.cache import StaleCacheWarning, cache_info, clear_cache, set_cache_dir
from naijastats.cbn import exchange_rates, nfem_rates, reserves
from naijastats.dhs import dhs, dhs_indicators
from naijastats.faac import faac, faac_releases
from naijastats.food import food_items, food_prices, food_releases
from naijastats.gdp import gdp, gdp_releases, gdp_sectors
from naijastats.monetary import (
    interbank_rates,
    interest_rate_series,
    interest_rates,
    money_supply,
    money_supply_series,
)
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
from naijastats.website import catalog, load, load_table
from naijastats.worldbank import (
    INDICATORS,
    indicator,
    list_indicators,
    world_bank,
    world_bank_indicators,
)

__version__ = "0.13.1"

__all__ = [
    "INDICATORS",
    "SOURCES",
    "MirrorDataWarning",
    "NaijaDataError",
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
    "gdp_releases",
    "gdp_sectors",
    "growth",
    "indicator",
    "inflation",
    "interbank_rates",
    "interest_rate_series",
    "interest_rates",
    "jobs",
    "list_indicators",
    "load",
    "load_table",
    "merge_states",
    "money_supply",
    "money_supply_series",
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
    "world_bank",
    "world_bank_indicators",
    "zones",
]
