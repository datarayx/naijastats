---
title: 'naijastats: Nigerian official statistics as tidy data in Python'
tags:
  - Python
  - official statistics
  - Nigeria
  - economics
  - public health
  - reproducibility
authors:
  - name: Kenneth Apeh
    # orcid: TODO add your ORCID iD (format 0000-0000-0000-0000)
    corresponding: true
    affiliation: 1
affiliations:
  - name: Datarayx Insight, Abuja, Nigeria
    index: 1
date: 13 December 2026  # TODO: update on submission (not before 9 June 2027)
bibliography: paper.bib
---

<!--
DRAFT: kept on the joss-paper branch until submission.
JOSS screening (2026) requires, before submission:
  1. more than six months of public development history (repository public since 8 December 2026);
  2. evidence that the software is used in research (see "Research impact statement");
  3. good open-source practice (releases, tests, CI, docs, CONTRIBUTING: in place).
Sections marked TODO must be completed with real evidence, not plans.
-->

# Summary

Nigeria is Africa's most populous country, and its official statistics come from many
publishers. Inflation and food prices come from the National Bureau of Statistics (NBS);
exchange rates, interest rates, money supply and oil data from the Central Bank of Nigeria
(CBN); health indicators from the Demographic and Health Surveys (DHS); and data on children
from UNICEF's Multiple Indicator Cluster Surveys (MICS). Each publisher uses its own formats.
Many of the most-used NBS series are released only as Excel workbooks whose layout changes from
release to release.

`naijastats` is a Python package that fetches these statistics from the official sources and
returns them as tidy pandas DataFrames [@mckinney2010], one row per observation, with consistent
column names and date types. A single call such as `ns.state_inflation()`, `ns.exchange_rates()`
or `ns.dhs("stunting", level="state")` replaces downloading files, finding the right sheet and
cleaning headers by hand. State names are harmonised across sources, so indicators from
different publishers can be joined directly for all 36 states and the Federal Capital Territory.

# Statement of need

Researchers, students and analysts working on Nigeria spend much of their time gathering and
cleaning data before any analysis begins. The difficulty is not only effort but
reproducibility. A study that relies on figures copied by hand from a spreadsheet downloaded on
a given day cannot easily be rerun or checked. Concerns about the reliability and accessibility
of African development statistics are long-standing [@jerven2013]. Making official figures
findable, accessible, interoperable and reusable [@wilkinson2016] in a scripted workflow is a
practical step towards better research on the country.

`naijastats` serves three groups. **Researchers** in economics and public health can write
analyses that fetch their data from the source each time they run. **Teachers** get real
Nigerian data for statistics and econometrics courses: the package ships worked notebooks with
exercises and an offline cache for classrooms with poor connectivity. **Analysts** in
government, development organisations and business can track prices, exchange rates and state
indicators without proprietary tools. Every function documents its publisher, coverage and
terms of use, and `ns.sources()` returns this information as a table for citation.

# State of the field

General-purpose clients exist for some of the international sources used here. `wbgapi`
[@wbgapi] accesses the World Bank's data API. `rdhs` [@watson2019] is an R client for the DHS
Program API and microdata. `unicefData` [@unicefdata] covers the UNICEF Data Warehouse in R,
Python and Stata. `naijastats` builds on these sources' public APIs rather than replacing these
clients. Its contribution is the Nigerian sources that have no API and the harmonisation across
publishers. For NBS, the package parses the Excel releases themselves. Before this package, no
open-source tool did this for state inflation, the Selected Food Price Watch or GDP on the 2019
base. The closest Nigerian project, `opennaijR` [@opennaijr], is an R package focused mainly on
CBN series. Commercial services offer cleaned Nigerian data through paid APIs, but they cannot
be cited or audited as open research software.

The design question was whether to contribute to an existing client instead of writing a new
package. The general-purpose clients are organised around one publisher each. Nigerian
research questions usually combine several, for example food inflation from NBS with stunting
from DHS and the exchange rate from CBN. That combination needs shared state names, date
conventions and error handling, which belong in a country-level package.

# Software design

**Tidy, source-faithful output.** Every function returns a long ("tidy") DataFrame with a
small, stable set of columns. Values are never altered. Where a publisher's file contains a
likely keying error, `naijastats` keeps the published value and adds a boolean `suspect` column,
based on a rolling-median rule documented in each function. Duplicate entries keep the
publisher's later figure. Placeholder values such as `0` or `NIL` become missing values. This
lets users see and decide on data problems rather than inherit silent corrections.

**Live by default, cached on request.** Data are fetched from the publisher on each call, so
results reflect revisions. An optional disk cache (`ns.set_cache_dir()`) stores responses
that parsed successfully. If a source is unreachable, the package falls back to the cached copy
with a `StaleCacheWarning` that states its age. This supports offline teaching without hiding
staleness.

**Defensive parsing of unstable files.** NBS workbooks change sheet names, header rows and
state spellings between releases. Parsers locate tables by content, not by fixed cell
positions, and validate the result against the known set of states and items. If a layout
changes in a way the parser cannot handle, the package raises a clear error rather than
returning wrong numbers.

**Continuous checking against the real sources.** The test suite has two layers. Offline tests
replay recorded responses and run on every commit for Python 3.10–3.13. Live tests call every
source and compare selected values with figures checked by hand. A scheduled GitHub Actions
workflow runs the live tests daily and opens an issue labelled `upstream-change` when a source
breaks, closing it again when the check passes. The issue is a public record of the data
sources' stability.

**Scope boundaries.** The package uses published indicators only. It does not redistribute
survey microdata (DHS, MICS), which require registration with their owners, and it records each
source's licence and required citation.

![Share of children aged 7–14 who can read a simple text, by state, from MICS 2021, produced
with `ns.unicef("foundational_reading", level="state")`. One of the gallery examples in the
documentation.](reading-states.png){width="80%"}

# Research impact statement

`naijastats` is distributed on PyPI, archived on Zenodo with a DOI for every release
[@naijastats], and documented at <https://datarayx.github.io/naijastats/>. The documentation
includes executed notebooks for teaching: exchange-rate pass-through to inflation, Nigeria
compared with peer economies, and a comparison of the states on health, learning and prices.
These notebooks reproduce standard analyses end to end from the official sources.

TODO before submission: replace this paragraph with specific, verifiable evidence of use in
research, for example:

- papers or preprints that use `naijastats` (with DOIs), such as the author's own work;
- courses or research groups that use it (name, institution, term);
- external issues, pull requests or downstream packages;
- download statistics.

JOSS will not accept statements about intended future use.

# AI usage disclosure

Generative AI was used in developing this software and paper. Claude (Anthropic; Claude Opus
models, 2026) was used, under the author's direction, for:

- code generation and refactoring of the data-access modules;
- test scaffolding;
- documentation, example notebooks and gallery scripts;
- drafting this paper.

The author framed the problem, chose the sources and the package's design principles (tidy
output, never altering published values, flagging suspect entries, live fetching with an
optional cache), and reviewed, edited and validated all AI-assisted output. Data values were
checked against the publishers' own releases, and the live test suite compares the package's
output with hand-verified figures. TODO: the author must confirm this statement is complete and
accurate before submission.

# Acknowledgements

The author thanks the National Bureau of Statistics, the Central Bank of Nigeria, The DHS
Program, UNICEF and the World Bank for publishing their data openly. This work received no
specific funding. TODO: confirm, and declare any conflicts of interest.

# References
