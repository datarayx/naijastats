"""Generate docs/teaching.md from the bundled datasets' documentation (their JSON files).

Run: python scripts/gen_teaching_page.py   (the docs workflow runs it before every build)
"""

from pathlib import Path

import naijastats as ns

lines = [
    "# Teaching datasets",
    "",
    "Six small, cleaned datasets ship **inside** naijastats. They work offline and give the same",
    "numbers every time, so a whole class, or every reader of an exercise, sees identical data.",
    "Each comes with column definitions, sources to cite, caveats and exercises.",
    "",
    "```python",
    "import naijastats as ns",
    "",
    "ns.datasets.list_datasets()                  # what's available",
    'df = ns.datasets.load("states")             # a DataFrame, no internet needed',
    'print(ns.datasets.describe("states"))       # definitions, sources, exercises',
    "```",
    "",
    "The datasets are fixed snapshots taken from the official sources with the live functions",
    "(e.g. `ns.dhs()`, `ns.exchange_rates()`), which you should use for the latest figures. Values",
    "are as the publishers released them; the snapshots only select, reshape and average.",
    "",
    "| Dataset | What it is | Rows | Unit |",
    "|---|---|---|---|",
]
table = ns.datasets.list_datasets()
for _, r in table.iterrows():
    lines.append(
        f"| [`{r['name']}`](#{r['name']}) | {r['title']} | {r['rows']} | {r['unit']} |"
    )

for name in table["name"]:
    m = ns.datasets.info(name)
    lines += [
        "",
        f"## `{name}`",
        "",
        f"**{m['title']}.** {m['description']}",
        "",
        f"*{m['rows']} rows, one per {m['unit_of_observation']}. Snapshot taken {m['snapshot']}.*",
        "",
        "| Column | Definition |",
        "|---|---|",
        *(f"| `{c}` | {d} |" for c, d in m["columns"].items()),
        "",
        "**Things to know**",
        "",
        *(f"- {n}" for n in m.get("notes", [])),
        "",
        "**Exercises**",
        "",
        *(f"{i}. {e}" for i, e in enumerate(m["exercises"], 1)),
        "",
        "**Cite:** " + "; ".join(m["sources"]) + ". Data via naijastats.",
    ]

lines += [
    "",
    "## Licence",
    "",
    "The datasets are redistributed with attribution under each publisher's terms: UNICEF",
    "(CC BY 3.0 IGO) and the World Bank (CC BY 4.0) license their data openly; NBS, CBN and The",
    "DHS Program publish theirs as public information to be cited. Cite the original sources",
    "listed for each dataset, and naijastats if it helped ([how to cite](cite.md)).",
    "",
    "**For maintainers:** the snapshots are rebuilt by the *Build teaching datasets* workflow",
    "(`scripts/build_datasets.py`), which pushes them to a review branch before they are copied",
    "into `src/naijastats/datasets/data/`.",
    "",
]
Path("docs/teaching.md").write_text("\n".join(lines))
print("wrote docs/teaching.md")
