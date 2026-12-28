# Jobs, poverty and population

Figures for every state from **National Bureau of Statistics** (NBS) reports. NBS publishes them as
PDFs, so they were read from the reports, checked, and bundled with the package. They work offline.

```python
import naijastats as ns

ns.jobs()  # unemployment and more, each quarter, October 2022 to June 2024
ns.jobs("state")  # every state in 2023
ns.jobs(state=["Lagos", "Kano"], sex="all")  # two states: total, men and women
ns.poverty()  # people lacking several basics, every state, 2022
ns.population()  # projected population, every state, 2023
```

## How they were checked

- Every job rate agrees with the counts it is made from, for the total, men and women.
- The states add up to NBS's national figures: 221,250,127 people, 132.92 million people in
  multidimensional poverty, and 5.4% unemployment in 2023.

These checks also run as tests every time the package changes.

## Things to know

**Jobs.** Anyone who did an hour of paid work in the week counts as employed. NBS adopted this method
in 2023, so do not compare these rates with the 33.3% of 2020. The latest quarter NBS has reported is
April to June 2024. There is no separate figure for the last quarter of 2023. State figures come from
a sample of homes, and those for young people rest on few interviews in some states.

**Poverty.** This is the multidimensional index: it counts what people lack, not their income. For the
national poverty line use `ns.world_bank("SI.POV.NAHC")`, and do not compare the two. If the intervals
of two states overlap, you cannot say which is higher. NBS says Borno's figure does not represent the
whole state.

**Population.** These are projections by the National Population Commission from the 2006 census, not a
count. For the whole country each year use `ns.world_bank("population")`.

## Columns

| function | columns |
|---|---|
| `jobs()` | `date`, `participation_rate`, `employment_ratio`, `unemployment_rate`, `youth_unemployment_rate`, `urban_unemployment_rate`, `rural_unemployment_rate`, `underemployment_rate`, `self_employed_rate`, `informal_rate` |
| `jobs("state")` | `year`, `state`, `sex`, `labour_force`, `employed`, `unemployed`, `unemployment_rate`, `underemployment_rate`, `youth_unemployment_rate`, `youth_neet_rate`, `informal_rate`, `self_employed_rate` |
| `poverty()` | `year`, `state`, `headcount_pct`, `headcount_low`, `headcount_high`, `intensity_pct`, `mpi`, `poor_millions` |
| `population()` | `year`, `state`, `sex`, `population` |

Rates are in percent. Young means aged 15 to 24. `youth_neet_rate` is the share of young people not in
school, work or training. `df.attrs["source_url"]` gives the report behind each table.

## Example: money per person

```python
money = ns.faac(item="total_net").merge(ns.population(), on="state")
money["naira_per_person"] = money["value"] / money["population"]
```

The population is an estimate for 2023, so treat the result as approximate.

## Sources

- NBS, [Nigeria Labour Force Survey Q2 2024](https://nigerianstat.gov.ng/pdfuploads/NLFS_Q2_2024.pdf) and
  [Annual Report 2023](https://nigerianstat.gov.ng/pdfuploads/Annual_Nigerian_Labour_Force_Survey_Report.pdf)
- NBS, [Nigeria Multidimensional Poverty Index 2022](https://nigerianstat.gov.ng/download/1241254)
- NBS, [Demographic Bulletin 2023](https://microdata.nigerianstat.gov.ng/index.php/catalog/182/related-materials)
