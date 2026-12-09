"""Generate docs/sources.md from the SOURCES registry, so the website never drifts from the code.

Run: python scripts/gen_sources_page.py   (the docs workflow runs it before every build)
"""

from pathlib import Path

from naijastats.sources import SOURCES

STATUS = {"ready": "✅ ready", "planned": "🛠 planned"}

lines = [
    "# Sources",
    "",
    "Where every dataset in naijastats comes from. This page is generated from the code",
    "(`src/naijastats/sources.py`); the same table is available in Python with `ns.sources()`.",
    "",
    "| Function | Dataset | Publisher | Frequency | Licence / terms | Status |",
    "|---|---|---|---|---|---|",
]
for fn, s in SOURCES.items():
    lines.append(
        f"| `{fn}()` | [{s['dataset']}]({s['url']}) | {s['publisher']} | {s['frequency']} "
        f"| {s['terms']} | {STATUS.get(s['status'], s['status'])} |"
    )
lines += ["", "## Details", ""]
for fn, s in SOURCES.items():
    lines += [
        f"### `{fn}()`",
        "",
        f"- **Dataset:** {s['dataset']}",
        f"- **Publisher:** {s['publisher']}",
        f"- **Web page:** <{s['url']}>",
        f"- **Retrieved from:** {s['endpoint']}",
        f"- **Coverage:** {s['coverage']}",
        f"- **How it's fetched:** {s['retrieval']}",
        "",
    ]
lines += [
    "## Our data policy",
    "",
    "- Values come straight from the publisher; nothing is estimated or filled in.",
    "- Anything not yet supported is marked *planned*, never approximated.",
    (
        "- Found a problem with the data? "
        "[Open an issue](https://github.com/datarayx/naijastats/issues) with a link to the source."
    ),
    "",
]
out = Path(__file__).resolve().parents[1] / "docs" / "sources.md"
out.write_text("\n".join(lines), encoding="utf-8")
print(f"Wrote {out}")
