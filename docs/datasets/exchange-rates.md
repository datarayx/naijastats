# Exchange rates (CBN)

Official exchange rates published daily by the **Central Bank of Nigeria**, in naira per unit of
foreign currency.

```python
ns.exchange_rates(currency=None, start=None, end=None, wide=False, value="central")
```

| Argument | Meaning |
|---|---|
| `currency` | CBN label (`"US DOLLAR"`) or ISO code (`"USD"`), or a list. Default: all currencies. |
| `start`, `end` | Inclusive date bounds, e.g. `"2026-11-01"`. Without `start` you get the latest few weeks; an earlier `start` (as far back as `"2001-12-10"`) reads the full CBN archive. |
| `wide` | `True` returns one column per currency, dates as the index. |
| `value` | Which rate to use when `wide=True`: `"buying"`, `"central"` or `"selling"`. |

## Output

Long format, one row per currency per day:

| column | type | description |
|---|---|---|
| `date` | datetime | rate date |
| `currency` | str | CBN currency label, upper case |
| `buying` | float | CBN buying rate (₦ per unit) |
| `central` | float | CBN central rate (₦ per unit) |
| `selling` | float | CBN selling rate (₦ per unit) |
| `suspect` | bool | `True` where CBN's published figures look like a keying error (see below) |

## Currency codes

| ISO code | CBN label |
|---|---|
| USD | US DOLLAR |
| GBP | POUNDS STERLING |
| EUR | EURO |
| CHF | SWISS FRANC |
| JPY | YEN |
| CNY | YUAN/RENMINBI |
| ZAR | SOUTH AFRICAN RAND |
| SAR | RIYAL |
| AED | UAE DIRHAM |
| DKK | DANISH KRONA |
| XOF | CFA |

CBN also publishes SDR (code `XDR` works too) and WAUA (the West African Unit of Account); use
those labels directly.

## History back to 2001

```python
usd = ns.exchange_rates("USD", start="2001-12-10")  # every published day since Dec 2001
usd = usd[~usd["suspect"]]  # optional: drop likely keying errors
usd.set_index("date")["central"].resample("YE").mean()  # annual averages
```

The first call with an early `start` downloads the CBN archive (about 8 MB, a few seconds); it is
then kept for the rest of your Python session, so further calls are instant.

## How the archive is tidied

naijastats **never changes a rate CBN published**. It only:

- **cleans labels:** strips stray spaces and tabs, and maps old names to today's
  (`DANISH KRONER` → `DANISH KRONA`, `POUND STERLING` → `POUNDS STERLING`, `JAPANESE YEN` → `YEN`);
- **drops 11 rows labelled `NAIRA` or `POESO`**, which are not foreign-currency rates;
- **keeps CBN's latest entry when a date appears twice** (CBN's correction), e.g. two different US
  dollar rates for 22 February 2024;
- **flags `suspect` rows** instead of removing them: about 0.25% of the archive, where buying,
  central and selling are out of order, or the central rate is more than 30% away from the median
  of the surrounding week. Examples: the US dollar at ₦1,376.80 on 9 December 2003 (₦136.80 the day
  before), the euro at ₦755,240.93 on 5 December 2005. Genuine moves such as the June 2016 and June
  2023 devaluations are not flagged, because the weekly median moves with them.

## Official market rate (NFEM): `ns.nfem_rates()`

The **Nigerian Foreign Exchange Market (NFEM)** rate is the naira–dollar rate set by trading each
business day, which CBN publishes with the day's range and volume.

```python
ns.nfem_rates()  # every day CBN publishes, from December 2024
ns.nfem_rates(start="2026-01-01")
```

| column | description |
|---|---|
| `date` | business day |
| `nfem_rate` | the NFEM rate: volume-weighted average of the day's trades (₦ per US$) |
| `high`, `low`, `close` | the day's highest, lowest and closing rate (₦ per US$) |
| `simple_avg` | simple (unweighted) average rate (₦ per US$) |
| `interbank_turnover_usd`, `interbank_deals` | turnover (US$) and number of deals in the interbank segment |
| `total_turnover_usd`, `total_deals` | turnover (US$) and number of deals across the NFEM |

Deals and turnover are reported **from March 2026**. Before that, CBN's feed shows a deal count of 0
with blank turnover, meaning "not reported", so naijastats returns those as missing (NaN) rather
than zero. CBN lists a few days twice with identical figures; each day appears once here. On a
handful of days the published close or average sits slightly outside the day's high–low range;
those values are kept as published.

`ns.exchange_rates("USD")["central"]` and `ns.nfem_rates()["nfem_rate"]` are close but not
identical: the first is CBN's official central rate, the second the market's weighted average.

## Coverage and caveats

- **Daily, from 10 December 2001** for the US dollar, pound, euro, yen, CFA and WAUA; other
  currencies start later (e.g. yuan 2011, rand 2017, UAE dirham 2026).
- These are **official** CBN rates, not parallel-market rates. How CBN sets its official rate has
  changed over time (notably in 2016 and 2023), so check which regime a period falls in before
  comparing across years.

**Source:** Central Bank of Nigeria, [Exchange Rates](https://www.cbn.gov.ng/rates/ExchRateByCurrency.html).
