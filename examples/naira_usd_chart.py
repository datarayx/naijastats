"""Gallery example: the naira against the US dollar, 2000 to the latest year.

Run:  python examples/naira_usd_chart.py   (needs matplotlib: pip install matplotlib)
Writes naira-usd.png in the current folder.
"""

from pathlib import Path

import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

import naijastats as ns

# 1. Data: official rate, naira per US$ (annual average), from the World Bank
fx = ns.world_bank("official_exchange_rate", start=2000)
d = dict(zip(fx["year"], fx["value"]))
first, last = min(d), max(d)

# 2. Chart
BLUE, INK, INK2 = "#257de0", "#191919", "#666666"
fig, ax = plt.subplots(figsize=(12, 6.75), dpi=150)
fig.subplots_adjust(left=0.08, right=0.95, top=0.80, bottom=0.17)
ax.plot(fx["year"], fx["value"], color=BLUE, lw=3, solid_capstyle="round", zorder=3)

marks = {
    first: f"₦{d[first]:,.0f}",
    2016: "2016 float",
    2023: "2023 unification",
    last: f"₦{d[last]:,.0f}",
}
for year, label in marks.items():
    if year not in d:
        continue
    ax.scatter([year], [d[year]], s=70, color=BLUE, edgecolor="white", linewidth=2, zorder=4)
    text = label if year in (first, last) else f"₦{d[year]:,.0f}\n{label}"
    ha = "center" if year in (first, last) else "right"
    off = (0, 14) if year in (first, last) else (-10, 12)
    ax.annotate(
        text,
        (year, d[year]),
        xytext=off,
        textcoords="offset points",
        ha=ha,
        va="bottom",
        fontsize=13,
        color=INK,
        fontweight="bold" if year in (first, last) else "normal",
    )

ax.set_ylim(0, max(d.values()) * 1.15)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"₦{v:,.0f}"))
ax.grid(axis="y", color="#e6e6e6", lw=1)
ax.set_axisbelow(True)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color("#bdbdbd")
ax.tick_params(colors=INK2, labelsize=12, length=0)

ratio = d[last] / d[first]
fig.text(
    0.08,
    0.92,
    f"The naira against the US dollar, {first}–{last}",
    fontsize=22,
    fontweight="bold",
    color=INK,
)
fig.text(
    0.08,
    0.86,
    f"Official exchange rate, naira per US$ (annual average). "
    f"About {ratio:.0f}× weaker over the period.",
    fontsize=13.5,
    color=INK2,
)
fig.text(
    0.08,
    0.035,
    "Source: World Bank (PA.NUS.FCRF) via naijastats  ·  pip install naijastats",
    fontsize=10.5,
    color=INK2,
)
# Optional: Datarayx Insight logo, bottom right (used for the gallery image)
logo_file = Path(__file__).resolve().parents[1] / "docs" / "assets" / "datarayx-logo.png"
if logo_file.exists():
    logo = mpimg.imread(logo_file)
    w = 0.15
    h = w * logo.shape[0] / logo.shape[1] * (12 / 6.75)
    lax = fig.add_axes([0.95 - w, 0.032, w, h])
    lax.imshow(logo)
    lax.axis("off")

fig.savefig("naira-usd.png", facecolor="white")
print(f"Saved naira-usd.png ({first}: ₦{d[first]:,.0f} → {last}: ₦{d[last]:,.0f}, {ratio:.1f}×)")
