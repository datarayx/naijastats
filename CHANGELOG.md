# Changelog

## 1.0.0 (2027-01-02)
**The names are now stable.** Functions, options and columns will keep working in every version before 2.0.
If a name changes, the old one still works until 2.0, with a warning. The promise covers everything in the new [function reference](https://datarayx.github.io/naijastats/reference/). Nothing
was renamed or removed since 0.14.0, so code that runs on 0.14 without warnings needs no edits.

- **New:** a function reference that lists every function with its options and columns.
- **Every table now names its source.** `df.attrs` holds the title, publisher, web address, terms and the
  day of download (`retrieved`), with the NBS release the figures come from (`release`) and, if the nightly
  NBS backup was used, when it was taken (`backup`). Before, only `ns.load_table()`, `ns.jobs()`,
  `ns.poverty()` and `ns.population()` gave any of this. Columns and figures have not changed.
- `ns.set_cache_dir(max_age_hours=0)` now always tries the source. On Windows it could reuse a copy saved
  a moment earlier.
- Tested on Python 3.14, Windows and Mac, and with the oldest supported libraries. The same tests now
  run before each release is published to PyPI.

## 0.14.0 (2026-12-28)
Clearer names, ahead of 1.0. **Old function and option names keep working until 2.0**, with a warning
that gives the new name. **Renamed columns change now**, so code that reads them by name needs an edit.

| Function | Old column | New column |
|---|---|---|
| `ns.inflation()`, `ns.state_inflation()` | `index` | `cpi` |
| `ns.inflation()` | `index_12m_avg` | `cpi_12m_avg` |
| `ns.faac()` | `month` | `date` |
| `ns.dhs()`, `ns.unicef()` | `area` | `state` or `zone`, to match the level; none for national figures |
| `ns.dhs_indicators()` | `dhs_id` | `code` |

| Old function or option | New |
|---|---|
| `ns.indicator(name=...)` | `ns.world_bank(indicator=...)` |
| `ns.list_indicators()` | `ns.world_bank_indicators()`, with columns `indicator, code, label` |
| `ns.load()` | `ns.load_table()` |
| `ns.exchange_rates(value=...)` | `rate=` |
| `ns.to_usd(how="yearly")`, `ns.to_naira(how="yearly")` | `frequency="annual"` |
| `ns.deflate(period="year")`, `"quarter"`, `"month"` | `frequency="annual"`, `"quarterly"`, `"monthly"` |
| `ns.jobs(sex=None)`, `ns.population(sex=None)` | `sex="all"` |

- **New:** `ns.money_supply_series()` and `ns.interest_rate_series()` list the series you can ask for,
  `ns.gdp_releases()` lists the NBS GDP files, and `ns.NaijaDataError` can be caught directly.
- `ns.states(zone="south south")` works in any capitals, with or without a hyphen.
- `ns.to_usd()` and `ns.deflate()` know that `ns.faac()` is monthly, so they no longer warn about it.
- The columns of the bundled tables (`ns.datasets`) and of the nightly NBS backup have not changed.

## 0.13.1 (2026-12-28)
- **Corrected: annual and quarterly amounts in dollars and real terms.** `ns.to_usd()`,
  `ns.to_naira()` and `ns.deflate()` used the rate or CPI of the first month for tables from
  `ns.gdp()`. They now use the average of the whole year or quarter. GDP in dollars was 42% too high
  for 2023 and 57% too high for 2024, so **please redo any such figures made with 0.11 to 0.13**.
  For your own tables, use `how="yearly"` or `"quarterly"`, or `period="year"` or `"quarter"`; you
  get a warning if the dates look annual or quarterly. `deflate()` now also uses the year's average
  for a `year` column.
- **Corrected: `end="2024-12"` now includes all of December**, and `2024` or `"2024"` means the whole
  year, in every function that takes dates. Daily data used to stop on the first day.
- **The disk cache no longer saves a maintenance page or a damaged file.** If a source sends one,
  your saved copy is used, with a warning.
- **Unknown names raise an error** instead of returning an empty table: currencies in
  `ns.exchange_rates()`, rates in `ns.interbank_rates()`, states and items in `ns.faac()`.
  `ns.faac("FCT")` and other common spellings now work.
- The NBS backup warning says whether NBS was down or its page or file could not be read.
- `ns.food_prices()` keeps the months that have prices when another month's table is empty. Thanks to
  @AndreLBGit.
- `ns.sources()` now lists `ns.load()`.

## 0.13.0 (2026-12-24)
- **Jobs, poverty and population for every state.** `ns.jobs()` (unemployment, underemployment,
  informal work: quarterly for Nigeria, and every state in 2023 by sex), `ns.poverty()` (NBS's
  multidimensional poverty index for 2022, with its intervals) and `ns.population()` (2023
  projections by sex). Read from NBS's PDF reports, checked against the counts and national totals,
  and bundled, so they work offline.
- **Five more World Bank shortcuts** for `ns.indicator()`: `school_enrolment_primary`,
  `literacy_rate`, `maternal_mortality`, `cereal_yield` and `access_electricity`. Thanks to
  @preetmali.

## 0.12.0 (2026-12-23)
- **Every table on the NaijaStats website, with one command (`ns.load()`).** `ns.load("treasury_bills")`,
  `ns.load("telecoms")`, `ns.load("fuel_prices")` and so on. This adds treasury bill rates, phone lines
  and internet use (NCC), petrol and cooking gas prices (NMDPRA) and FAAC since July 2019.
  `ns.catalog()` lists the tables with their publishers and dates.

## 0.11.0 (2026-12-21)
- **Analysis helpers.** `ns.deflate()` (real terms with NBS CPI, or any price index you pass),
  `ns.to_usd()` and `ns.to_naira()` (CBN rates, daily or monthly average), `ns.rebase()`,
  `ns.growth()` (matched by date, so gaps never compare the wrong months), `ns.state_name()` and
  `ns.merge_states()` (join any two tables by state after cleaning names like "NASSARAWA" and
  "FCT Abuja"). They work on any table and add a column; your numbers are never changed.
- `ns.indicator("cpi")`: World Bank consumer price index (2010 = 100), for deflating years
  before 2023.
- FAAC allocations are now in the nightly NBS backup too.

## 0.10.0 (2026-12-21)
- **Backup for NBS outages.** A nightly job saves the parsed NBS tables (inflation, state
  inflation, food prices, GDP on the 2019 base) to the `data-mirror` branch. When NBS can't be
  reached, those functions use the backup and warn with `ns.MirrorDataWarning`, giving its date.
  Turn off with `NAIJASTATS_MIRROR=0`. Live tests always check NBS itself.
- **State finances: FAAC allocations (`ns.faac()`).** What each state government and each of the
  774 local government councils received from the Federation Account each month, item by item
  (statutory allocation, derivation, deductions, VAT, ecological fund, total), from the OAGF
  tables on NBS. Checked against every published month: state totals match the printed totals,
  and all 774 councils are present. `ns.faac_releases()` lists the files.
- **External reserves (`ns.reserves()`).** CBN gross, liquid and blocked reserves in US$
  billions, daily since April 2006, with a monthly option and a `suspect` flag for keying errors.

## 0.9.0 (2026-12-14)
- **Teaching datasets (`ns.datasets`).** Six small, documented snapshots bundled with the package.
  They work offline and give the same numbers every time: `states` (37 states: health, learning,
  prices), `child_mortality_panel` (state x year, 2000–2021), `macro_monthly` (exchange rate,
  interest rates, money, oil, since 2009), `inflation_monthly`, `food_prices` and
  `peers_annual` (Nigeria and four peers since 1990). Each has column definitions, sources,
  caveats and exercises: `ns.datasets.describe("states")`.
- New notebook: comparing Nigeria's states on stunting, skilled births, under-5 mortality, reading
  and food inflation, combining `ns.dhs()`, `ns.unicef()` and `ns.state_inflation()`.

## 0.8.0 (2026-12-12)
- **Child indicators from UNICEF (MICS and UN estimates).** New `ns.unicef()`, from the UNICEF
  Data Warehouse API.
  - MICS-only topics: child labour, violent discipline, early childhood development and children
    with disabilities.
  - Yearly UN estimates: child and maternal mortality, vaccination, malnutrition, water and
    sanitation.
  - By state: under-5 and neonatal mortality every year 2000–2021 (UN IGME, with uncertainty
    intervals), and foundational reading and numeracy (MICS 2021).
  - `ns.unicef_indicators()` lists and searches the ~300 indicators for Nigeria.
- New gallery chart: children who can read, by state (MICS 2021).

## 0.7.0 (2026-12-12)
- **Health and household surveys.** New `ns.dhs()`: headline indicators from Nigeria's
  Demographic and Health Surveys (1990–2025) and Malaria Indicator Surveys (2010–2021) via The
  DHS Program API: child mortality, stunting, fertility, vaccination, maternal care, malaria,
  water, electricity and more, nationally, by zone (from 2003) and by state (from 2013), with
  confidence intervals. 23 friendly names, or any of ~4,000 DHS indicator IDs;
  `ns.dhs_indicators()` lists and searches them.
- New gallery chart: child stunting by state, showing the North–South divide (2024 DHS).

## 0.6.0 (2026-12-12)
- **Crude oil.** New `ns.crude_oil()`: Bonny Light price (US$ per barrel) and Nigeria's oil
  production and exports (million barrels per day), monthly from January 2006, from CBN.
  `frequency="daily"` gives the daily price from October 2009, with a `suspect` flag for likely
  keying errors.
- New gallery chart: oil and the naira since 2006.

## 0.5.0 (2026-12-12)
- **GDP by sector.** New `ns.gdp()`: real and nominal GDP for 57 activities and groups (from
  total GDP down to e.g. cement or telecoms), in billions of naira. By default the current NBS
  series on the **2019 base** (annual from 2019, quarterly from Q1 2023), read from NBS's release
  tables with the newest release winning. `base=2010` gives the previous series via CBN (annual
  1981–2024, quarterly 2010–2024). New `ns.gdp_sectors()` lists the sectors and how they nest.
- **Teaching notebooks**, shown on the website and runnable in Colab: *Exchange-rate pass-through
  to inflation* (annual and monthly regressions) and *Nigeria vs its peers* (growth, growth per
  person and inflation for Nigeria, Ghana, Kenya, South Africa and Egypt).
- New gallery chart: interest rates (MPR) vs inflation.

## 0.4.0 (2026-12-09)
- **CBN exchange-rate archive.** `ns.exchange_rates()` now reaches back to **December 2001**: give
  an early `start` (e.g. `"2001-12-10"`) and it reads the full CBN archive, cached for the session.
  Without `start` it still returns the latest few weeks from the small feed.
- New `suspect` column flags likely keying errors in CBN's published figures (about 0.25% of the
  archive); values are never changed. Old currency labels are mapped to today's, and when CBN
  publishes a date twice its later entry is kept.
- `XDR` accepted as an alias for SDR.
- New `ns.nfem_rates()`: the daily NFEM official market rate (naira per US dollar) from December
  2024, with the day's high, low, close, simple average, deals and turnover.
- New `ns.money_supply()`: M1, M2, M3, base money and credit aggregates (millions of naira),
  monthly from 1993 and annual 1960–1992.
- New `ns.interest_rates()`: Monetary Policy Rate, Treasury bill, deposit and lending rates,
  monthly from 2006.
- New `ns.interbank_rates()`: daily OBB, call and term rates from 2001, with a `suspect` flag.
- **Local cache for offline and classroom use.** `ns.set_cache_dir()` keeps every download on disk
  and reuses it for 24 hours (configurable); if a source is unreachable the last copy is used
  with a `StaleCacheWarning`. Also `ns.cache_info()`, `ns.clear_cache()` and the
  `NAIJASTATS_CACHE_DIR` environment variable. Off by default.

## 0.3.0 (2026-12-09)
- **NBS food prices.** New `ns.food_prices()`: average prices of about 42 food items from the
  NBS Selected Food Price Watch, national or by geopolitical zone, with month-on-month and
  year-on-year change and the highest- and lowest-priced state for each item.
- New `ns.food_items()` (the items covered) and `ns.food_releases()` (the releases available).
- Handles releases that cover two months (August–September 2025) and titles without a year.

## 0.2.0 (2026-12-09)
- **NBS inflation.** New `ns.inflation()`: national CPI and inflation (headline, food, core,
  all items less farm produce) from January 2023, base 2024 = 100, read from the latest NBS
  monthly release.
- New `ns.state_inflation()`: CPI and inflation for all 36 states + FCT, for any release month
  or range of months.
- New `ns.cpi_releases()`: list the NBS monthly CPI releases available (2024-base releases only;
  older 2009-base files are excluded so the two bases are never mixed).
- Downloads are cached for the session; new dependencies `openpyxl` and `python-calamine` for NBS Excel files (pandas 2.2 or newer).
- Daily live checks now include NBS.

## 0.1.3 (2026-12-09)
- Documentation: removed references to other projects.

## 0.1.2 (2026-12-09)
- README: removed the Related projects section.

## 0.1.1 (2026-12-09)
- New `ns.sources()`: publisher, URL, licence and status for every dataset.
- README rewritten with coverage table and data-provenance policy; added SECURITY.md.
- Documentation website: https://datarayx.github.io/naijastats/

## 0.1.0 (2026-12-09)
- First release: `exchange_rates()` (CBN), `indicator()` and `list_indicators()` (World Bank),
  `states()` and `zones()` reference data.
