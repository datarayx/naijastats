# Child indicators: MICS and UN estimates (UNICEF)

Indicators on children and women from the **UNICEF Data Warehouse**. It includes Nigeria's
**Multiple Indicator Cluster Surveys** (MICS 2007, 2011, 2016–17, 2021, run by NBS with UNICEF)
alongside DHS results and the UN's yearly estimates:

- child mortality (UN IGME);
- vaccination coverage (WHO/UNICEF);
- malnutrition (Joint Malnutrition Estimates);
- water and sanitation (JMP);
- maternal mortality and population (UN).

No key is needed.

```python
import naijastats as ns

ns.unicef("under5_mortality")  # yearly UN estimate, 1964-2024
ns.unicef(["child_labour", "violent_discipline", "early_childhood_development"])  # MICS 2021
ns.unicef("under5_mortality", level="state")  # 36 states + FCT, every year 2000-2021
ns.unicef("foundational_reading", level="state", sex="all")  # MICS 2021, girls and boys
ns.unicef("IM_DTP3")  # any UNICEF indicator code works too
ns.unicef_indicators()  # the friendly names
ns.unicef_indicators("breastfeeding", all_indicators=True)  # search all ~300 for Nigeria
```

## What it adds to `ns.dhs()`

- **Topics only MICS measures in Nigeria.** In MICS 2021:
    - 31.5% of children aged 5–17 were in child labour;
    - 90.4% of children aged 1–14 had experienced violent discipline at home;
    - 47.7% of children aged 24–59 months were developmentally on track;
    - 13.8% of children aged 2–17 had a functional difficulty (disability).
- **Yearly series instead of survey years.** For example, UN IGME estimates under-5 mortality
  at 208 per 1,000 in 1990, 177 in 2000 and 116 in 2024.
- **Under-5 and neonatal mortality for every state, every year from 2000 to 2021**, with 90%
  uncertainty intervals. In 2021 these run from about 52 per 1,000 in Bayelsa to 253 in Kebbi.
- **Foundational learning by state (MICS 2021).** This is the share of children aged 7–14 who
  can read a simple text. It ranges from 2% in Jigawa to 87% in Lagos; numeracy ranges from
  0.8% in Jigawa to 82% in Lagos.

## `ns.unicef()`

```python
ns.unicef(indicator, level="national", sex="total", start=None, end=None)
```

| Argument | Meaning |
|---|---|
| `indicator` | A friendly name (below) or any UNICEF indicator code, or a list. |
| `level` | `"national"`, or `"state"` for `under5_mortality`, `neonatal_mortality`, `foundational_reading`, `foundational_numeracy`. For other state figures use [`ns.dhs()`](dhs.md). |
| `sex` | `"total"` (default), `"female"`, `"male"` or `"all"`, where UNICEF publishes the split. |
| `start`, `end` | Years, inclusive. |

**Output:** `year, period, level, indicator, label, sex, age, value, ci_low, ci_high, unit, source`,
with a `state` column after `level` when you ask for states.

- `period` is the reference period as UNICEF gives it. A survey can be dated to its midpoint,
  e.g. `"2018-10"`.
- `source` names the survey or estimate behind each figure. Survey indicators such as stunting
  come from many surveys (DHS, MICS, national nutrition surveys). When two sources give a figure
  for the same year, both are kept, so filter on `source` when you want a consistent series.
- State names match [`ns.states()`](states.md).

## Friendly names

| Topic | Names |
|---|---|
| Mortality (yearly estimates) | `under5_mortality`, `infant_mortality`, `neonatal_mortality`, `under5_deaths`, `stillbirth_rate`, `maternal_mortality` |
| Vaccination (yearly estimates) | `dtp3_vaccination`, `measles_vaccination`, `bcg_vaccination` |
| Nutrition | `stunting` (surveys), `stunting_modelled` (yearly), `wasting`, `overweight_children`, `exclusive_breastfeeding`, `minimum_acceptable_diet` |
| Water, sanitation, hygiene (yearly) | `basic_water`, `basic_sanitation`, `open_defecation`, `basic_handwashing` |
| Child protection | `child_marriage_18`, `child_marriage_15`, `birth_registration`, `fgm`, `child_labour`, `violent_discipline` |
| Early childhood and disability (MICS 2021) | `early_childhood_development`, `early_childhood_education`, `children_with_disabilities` |
| Population | `population_under5`, `population_under18`, `life_expectancy` |
| By state only | `foundational_reading`, `foundational_numeracy` |

## Things to know

- **Model estimates and survey figures are different things.** UN IGME and the Joint
  Malnutrition Estimates smooth all available surveys into a yearly series. That series won't
  match any single survey's number. The state mortality figures are model estimates too, so
  read their uncertainty intervals.
- **MICS microdata are not used.** The full survey data need registration at
  [mics.unicef.org](https://mics.unicef.org/surveys). naijastats returns only the published
  indicators.

## Licence and citation

UNICEF datasets are licensed [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/).
Cite UNICEF and the original source given in the `source` column, for example:

> UNICEF Data Warehouse, United Nations Children's Fund, data.unicef.org. [Accessed *date*]

**Source:** [UNICEF Data Warehouse](https://data.unicef.org/country/nga/) (SDMX API at
sdmx.data.unicef.org). The MICS surveys are run by the National Bureau of Statistics with UNICEF.
