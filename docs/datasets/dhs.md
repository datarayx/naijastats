# Health and household surveys (DHS)

Headline indicators from Nigeria's **Demographic and Health Surveys** (DHS) and **Malaria
Indicator Surveys** (MIS): child mortality, nutrition, fertility, vaccination, maternal care,
malaria, water and electricity. They are fetched from The DHS Program's official indicator API,
nationally, by **geopolitical zone** (from 2003) and by **state** (from 2013).

```python
import naijastats as ns

ns.dhs("under5_mortality")  # national, every survey since 1990
ns.dhs("stunting", level="state", survey="NG2024DHS")  # 36 states + FCT
ns.dhs(["basic_vaccination", "zero_dose"], level="zone")
ns.dhs("CN_NUTS_C_HA2")  # any DHS indicator ID works too
ns.dhs_indicators()  # the headline names
ns.dhs_indicators("anemia", all_indicators=True)  # search all ~4,000 DHS indicators
```

## `ns.dhs()`

```python
ns.dhs(indicator, level="national", survey=None, start=None, end=None)
```

| Argument | Meaning |
|---|---|
| `indicator` | A headline name (below) or any DHS indicator ID, or a list. |
| `level` | `"national"`, `"zone"` (six zones; plus the four old regions of 1990 marked `region` in the `level` column) or `"state"`. |
| `survey` | Survey IDs such as `"NG2024DHS"`, `"NG2021MIS"`. Default: all. |
| `start`, `end` | Survey years, inclusive. |

**Output:** `survey, year, level, indicator, label, value, ci_low, ci_high, denominator`, with a
`state` or `zone` column after `level` when you ask for states or zones.
State names match [`ns.states()`](states.md) ("FCT Abuja" becomes "Federal Capital Territory").
Where DHS publishes several versions of an estimate, for example under-5 mortality over 5 or 10
years before the survey, its **preferred** estimate is returned.

## Headline indicators

| name | meaning | unit |
|---|---|---|
| `under5_mortality`, `infant_mortality`, `neonatal_mortality` | deaths before age 5, age 1, first month | per 1,000 live births |
| `fertility_rate` | total fertility rate | children per woman |
| `adolescent_birth_rate` | births to women aged 15–19 | per 1,000 women |
| `modern_contraception`, `unmet_need_family_planning` | women using a modern method; women with unmet need | % of all women |
| `antenatal_care_4plus`, `skilled_birth_attendance`, `facility_delivery` | maternal care | % |
| `basic_vaccination`, `zero_dose` | children with all 8 basic vaccines; with none | % of children 12–23 months |
| `stunting`, `wasting`, `underweight` | child malnutrition | % of children under 5 |
| `exclusive_breastfeeding` | infants under 6 months exclusively breastfed | % |
| `child_anaemia`, `women_anaemia` | any anaemia | % |
| `itn_use_children`, `malaria_prevalence_rdt` | children who slept under a treated net; malaria by rapid test | % |
| `improved_water`, `electricity` | households with an improved water source; with electricity | % of households |
| `women_literacy` | women who can read | % |

Not every indicator is measured in every survey (for example, under-5 mortality is not estimated
in the 2025 DHS, and malaria prevalence comes from the MIS rounds).

## Surveys

DHS: 1990, 2003, 2008, 2013, 2018, 2024, 2025. MIS: 2010, 2015, 2021. Sample designs and
definitions are kept comparable by DHS, but check the survey reports before comparing very old
rounds, and remember that each figure is a survey estimate with a confidence interval.

!!! warning "Imo, 2025 DHS: child nutrition figures"
    The 2025 DHS reports 0–0.8% stunting, wasting and underweight for Imo, against about 17%
    stunting in 2013, 2018 and 2024. naijastats returns the figures as published; check the DHS
    final report before using them, or use the 2024 round for state comparisons of nutrition.

## Citation (required by The DHS Program)

Please cite the DHS Program in any work that uses these figures:

> The DHS Program Indicator Data API, The Demographic and Health Surveys (DHS) Program. ICF.
> Originally funded by the United States Agency for International Development (USAID).
> Available from api.dhsprogram.com. [Accessed *date*]

naijastats returns published indicators only; it does not access or redistribute DHS microdata,
which researchers can request from [dhsprogram.com](https://dhsprogram.com/data/).

**Source:** [The DHS Program API](https://api.dhsprogram.com), with the National Population
Commission (NPC) and the National Malaria Elimination Programme (NMEP), Nigeria.
