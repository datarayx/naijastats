# Changelog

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
