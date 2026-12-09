"""Gallery example: headline inflation in every state, latest NBS release.

Run:  python examples/state_inflation_chart.py   (needs matplotlib: pip install matplotlib)
Writes state-inflation.png in the current folder.
"""

from pathlib import Path

import matplotlib.image as mpimg
import matplotlib.pyplot as plt

import naijastats as ns

# 1. Data: year-on-year headline inflation for all 36 states + FCT (latest NBS release)
st = ns.state_inflation(measure="headline").sort_values("yoy_pct")
month = st["date"].iloc[0]
national = ns.inflation(measure="headline", start=month, end=month)["yoy_pct"].iloc[0]
labels = st["state"].replace({"Federal Capital Territory": "FCT"})

# 2. Chart
BLUE, INK, INK2 = "#257de0", "#191919", "#666666"
fig, ax = plt.subplots(figsize=(9, 11.25), dpi=150)
fig.subplots_adjust(left=0.17, right=0.93, top=0.86, bottom=0.09)
bars = ax.barh(labels, st["yoy_pct"], color=BLUE, height=0.72, zorder=3)
for bar, v in zip(bars, st["yoy_pct"]):
    ax.text(
        bar.get_width() + 0.3,
        bar.get_y() + bar.get_height() / 2,
        f"{v:.1f}",
        va="center",
        fontsize=8.5,
        color=INK,
        zorder=6,
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6},
    )
ax.axvline(national, color=INK, lw=1.2, ls=(0, (4, 3)), zorder=2)
ax.text(
    national + 0.3,
    len(st) - 0.2,
    f"Nigeria {national:.2f}%",
    fontsize=9.5,
    color=INK,
    va="bottom",
    fontweight="bold",
)
ax.set_xlim(0, st["yoy_pct"].max() * 1.12)
ax.set_ylim(-0.6, len(st) + 0.4)
ax.grid(axis="x", color="#e6e6e6", lw=1, zorder=0)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color("#bdbdbd")
ax.tick_params(axis="y", length=0, labelsize=9, colors=INK)
ax.tick_params(axis="x", length=0, labelsize=9, colors=INK2)

fig.text(
    0.04, 0.95, f"Inflation by state, {month:%B %Y}", fontsize=19, fontweight="bold", color=INK
)
fig.text(
    0.04,
    0.915,
    "Headline inflation, year-on-year (%), all 36 states and the FCT",
    fontsize=11.5,
    color=INK2,
)
fig.text(
    0.04,
    0.035,
    f"Source: NBS, CPI {month:%B %Y} (Table 5) via naijastats  ·  pip install naijastats",
    fontsize=8.5,
    color=INK2,
)

# Optional: Datarayx Insight logo, bottom right (used for the gallery image)
logo_file = Path(__file__).resolve().parents[1] / "docs" / "assets" / "datarayx-logo.png"
if logo_file.exists():
    logo = mpimg.imread(logo_file)
    w = 0.22
    h = w * logo.shape[0] / logo.shape[1] * (9 / 11.25)
    lax = fig.add_axes([0.96 - w, 0.025, w, h])
    lax.imshow(logo)
    lax.axis("off")

fig.savefig("state-inflation.png", facecolor="white")
hi, lo = st.iloc[-1], st.iloc[0]
print(
    f"Saved state-inflation.png: highest {hi['state']} {hi['yoy_pct']:.1f}%, "
    f"lowest {lo['state']} {lo['yoy_pct']:.1f}%, Nigeria {national:.2f}%"
)
