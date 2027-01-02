# Cite naijastats

## Cite the data first

The numbers belong to their publishers. In your references, cite the **original source**, for example:

- Central Bank of Nigeria (2026). *Official exchange rates*. Retrieved via naijastats from https://www.cbn.gov.ng.
- World Bank (2026). *World Development Indicators*. Retrieved via naijastats from https://data.worldbank.org. Licence: CC BY 4.0.

- The DHS Program (2026). *The DHS Program Indicator Data API*. ICF. Originally funded by USAID. Available from api.dhsprogram.com. **Required** if you use `ns.dhs()`.
- UNICEF (2026). *UNICEF Data Warehouse*. United Nations Children's Fund, data.unicef.org. CC BY 3.0 IGO. If you use `ns.unicef()`, also cite the original source in its `source` column.

Each table has these details in `df.attrs`: the publisher, web address, release and the day it was
downloaded (see [Getting started](getting-started.md#check-where-the-data-come-from)).
`ns.sources()` lists every dataset.

## Then cite the tool

If naijastats helped your work, please also cite the package. It has a permanent DOI on
[Zenodo](https://doi.org/10.5281/zenodo.25109568):

> Apeh, K. (2026). *naijastats: Nigerian statistics as tidy pandas DataFrames*. Datarayx Insight.
> Zenodo. https://doi.org/10.5281/zenodo.25109568

This DOI always resolves to the latest version. To cite the exact version you used, open the
Zenodo page and pick that version's own DOI (v0.5.0 is
[10.5281/zenodo.25109569](https://doi.org/10.5281/zenodo.25109569)), and give the version number
from `ns.__version__`.

BibTeX:

```bibtex
@software{apeh_naijastats_2026,
  author    = {Apeh, Kenneth},
  title     = {naijastats: Nigerian statistics as tidy pandas DataFrames},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25109568},
  url       = {https://doi.org/10.5281/zenodo.25109568},
  note      = {Datarayx Insight. Python package}
}
```

GitHub also offers a ready-made citation from the repository's **"Cite this repository"** button,
generated from [CITATION.cff](https://github.com/datarayx/naijastats/blob/main/CITATION.cff).

## Using naijastats in teaching?

We'd love to hear about it. Tell us in an
[issue](https://github.com/datarayx/naijastats/issues) or at datarayx.insight@gmail.com.
