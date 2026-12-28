# Money and interest rates (CBN)

Money supply, policy and market interest rates, and daily interbank rates from the **Central
Bank of Nigeria**, read from the data feeds behind CBN's statistics pages.

```python
import naijastats as ns

ns.money_supply(["m1", "m2", "m3"], start="2015-01")  # millions of naira, monthly
ns.interest_rates("mpr")  # Monetary Policy Rate, monthly from Dec 2006
ns.interest_rates(["mpr", "treasury_bill", "prime_lending"], wide=True)
ns.interbank_rates("obb", start="2024-01-01")  # daily open buy-back rate
```

All three return long format (`date, series, value`; the interbank table uses `rate`), or one
column per series with `wide=True`.

## Money supply: `ns.money_supply()`

```python
ns.money_supply(series=None, start=None, end=None, frequency="monthly", wide=False)
```

Values are in **millions of naira**, monthly from **January 1993**. Use `frequency="annual"` for
CBN's annual figures for **1960–1992**; for those, `date` is 1 January of the year.
`ns.money_supply_series()` lists every series name.

| series | meaning |
|---|---|
| `m3` | broad money M3 (from December 2009) |
| `m2` | broad money M2 |
| `m1` | narrow money |
| `quasi_money` | quasi money (savings and time deposits) |
| `currency_outside_banks`, `demand_deposits` | components of M1 |
| `cbn_bills` | CBN bills held outside the banking system (part of M3) |
| `net_foreign_assets`, `net_domestic_assets`, `net_domestic_credit`, `other_assets_net` | balance-sheet counterparts of money |
| `credit_to_government`, `credit_to_federal_government`, `mirror_accounts` | net credit to government |
| `credit_to_private_sector` | credit to the private sector |
| `base_money`, `currency_in_circulation`, `bank_reserves`, `special_intervention_reserves` | reserve money and its components |

Series CBN does not report for a period (blank in the feed) are simply absent; zeros CBN
publishes for these aggregates are kept.

## Interest rates: `ns.interest_rates()`

```python
ns.interest_rates(series=None, start=None, end=None, wide=False)
```

Monthly, in **percent per year**, from **January 2006**. `ns.interest_rate_series()` lists every
series name.

| series | meaning |
|---|---|
| `mpr` | Monetary Policy Rate (introduced December 2006) |
| `mrr` | Minimum Rediscount Rate (which the MPR replaced; January 2006 only) |
| `interbank_call` | interbank call rate (monthly average) |
| `treasury_bill` | Treasury bill rate |
| `savings_deposit`, `deposit_1m`, `deposit_3m`, `deposit_6m`, `deposit_12m` | deposit rates |
| `prime_lending`, `max_lending` | prime and maximum lending rates |

CBN's feed shows `0.00` where a rate was not reported, for example the MPR for January to
November 2006, before it existed. Those months are left out rather than reported as 0%.

## Interbank rates: `ns.interbank_rates()`

```python
ns.interbank_rates(rate=None, start=None, end=None, wide=False)
```

Daily, in percent, from **August 2001**: `date, rate, value, low, high, suspect`.

| rate | meaning | published |
|---|---|---|
| `obb` | open buy-back (overnight, collateralised) | 2006 to date |
| `call` | call (overnight, uncollateralised) | 2001 to date |
| `7-day`, `30-day`, `60-day`, `90-day`, `180-day`, `360-day` | term rates | from 2001; each ends between 2017 and 2025 |
| `4-7 days`, `8-35 days` | occasional term rates | 2023–2025, a few days |

`value` is CBN's weighted average and `low`/`high` its published range, where it can be read.

**How the feed is tidied.** CBN types these figures by hand, and the archive shows it. naijastats
never changes a published value, but:

- days marked `NIL`, `-` or `0.0000` (no trades) are left out;
- an entry containing two different numbers (e.g. `3.00-6.00` in the average column) is left out,
  not guessed; the same number typed twice is read once, and `16,27` is read as 16.27;
- when CBN publishes a rate twice for a day, its later entry is kept;
- `suspect` is `True` for values above 300%, such as `1050` on 31 January 2023 (clearly 10.50).
  Genuine squeezes, with rates above 100% in 2016–2018, are not flagged.

**Source:** Central Bank of Nigeria: [Money and Credit Statistics](https://www.cbn.gov.ng/rates/mnycredit.html),
[Money Market Indicators](https://www.cbn.gov.ng/rates/mnymktind.html),
[Inter-bank Rates](https://www.cbn.gov.ng/rates/interbankrates.html).
