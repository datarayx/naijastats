"""Gallery example: child stunting by state, from the latest Demographic and Health Survey.

Run:  python examples/stunting_states_chart.py   (needs matplotlib: pip install matplotlib)
Writes stunting-states.png in the current folder.
"""

from pathlib import Path

import matplotlib.image as mpimg
import matplotlib.pyplot as plt

import naijastats as ns

# 1. Data: stunting by state in the 2024 DHS, plus the national rate.
# Why 2024 and not the newer 2025 DHS: in 2025 the published nutrition figures for Imo are 0-0.8%
# (stunting, wasting and underweight), against about 17% stunting in 2013, 2018 and 2024 - a
# measurement problem in that state's data. The 2024 round is the latest with sound state figures.
SURVEY = "NG2024DHS"
states = ns.dhs("stunting", level="state", survey=SURVEY)
survey = SURVEY
df = states.merge(ns.states()[["state", "zone"]], left_on="area", right_on="state")
year = int(df["year"].iloc[0])
national = ns.dhs("stunting", survey=survey)["value"].item()
df["region"] = df["zone"].str.startswith("North").map({True: "North", False: "South"})
df = df.sort_values("value")
df["label"] = df["area"].replace({"Federal Capital Territory": "FCT"})

# 2. Chart
NORTH, SOUTH, INK, INK2 = "#c2410c", "#257de0", "#191919", "#666666"
fig, ax = plt.subplots(figsize=(9, 11), dpi=150)
fig.subplots_adjust(left=0.2, right=0.93, top=0.88, bottom=0.07)
colors = df["region"].map({"North": NORTH, "South": SOUTH})
ax.barh(df["label"], df["value"], color=colors, height=0.68, zorder=3)
for y, (v, c) in enumerate(zip(df["value"], colors)):
    ax.text(v + 0.6, y, f"{v:.1f}", va="center", fontsize=8.5, color=INK)
ax.axvline(national, color=INK, lw=1, ls=(0, (3, 3)), zorder=4)
ax.text(
    national + 0.5, len(df) - 0.4, f"Nigeria {national:.1f}%", fontsize=9, color=INK, va="bottom"
)
ax.set_xlim(0, df["value"].max() * 1.12)
ax.set_ylim(-0.6, len(df) - 0.1)
ax.xaxis.set_visible(False)
for side in ("top", "right", "bottom", "left"):
    ax.spines[side].set_visible(False)
ax.tick_params(axis="y", length=0, labelsize=9, colors=INK)
# legend as coloured words
fig.text(0.2, 0.895, "■ Northern states", color=NORTH, fontsize=10, fontweight="bold")
fig.text(0.4, 0.895, "■ Southern states", color=SOUTH, fontsize=10, fontweight="bold")

north_avg = df.loc[df["region"] == "North", "value"].median()
south_avg = df.loc[df["region"] == "South", "value"].median()
fig.text(0.04, 0.96, "Child stunting by state", fontsize=20, fontweight="bold", color=INK)
fig.text(
    0.04,
    0.93,
    f"% of children under 5 who are too short for their age, {year} DHS. "
    f"Median state: North {north_avg:.0f}%, South {south_avg:.0f}%",
    fontsize=10.5,
    color=INK2,
)
fig.text(
    0.04,
    0.025,
    "Source: The DHS Program Indicator Data API (ICF, USAID) via naijastats  ·  "
    "pip install naijastats",
    fontsize=8,
    color=INK2,
)

# Optional: Datarayx Insight logo, bottom right (used for the gallery image)
logo_file = Path(__file__).resolve().parents[1] / "docs" / "assets" / "datarayx-logo.png"
if logo_file.exists():
    logo = mpimg.imread(logo_file)
    w = 0.2
    h = w * logo.shape[0] / logo.shape[1] * (9 / 11)
    lax = fig.add_axes([0.96 - w, 0.01, w, h])
    lax.imshow(logo)
    lax.axis("off")

fig.savefig("stunting-states.png", facecolor="white")
print(f"{survey}: national {national}%, median North {north_avg}%, South {south_avg}%")
print(df[["area", "zone", "value", "ci_low", "ci_high"]].to_string(index=False))
