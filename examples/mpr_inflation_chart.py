"""Gallery example: the Monetary Policy Rate against inflation, from January 2023.

Run:  python examples/mpr_inflation_chart.py   (needs matplotlib: pip install matplotlib)
Writes mpr-inflation.png in the current folder.
"""

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import pandas as pd

import naijastats as ns

# 1. Data: monthly MPR (CBN) and headline inflation (NBS), on the same months
infl = ns.inflation(measure="headline").set_index("date")["yoy_pct"]
mpr = ns.interest_rates("mpr", start=infl.index.min()).set_index("date")["value"]
df = infl.to_frame("inflation").join(mpr.rename("mpr"), how="inner").dropna()
df["real"] = df["mpr"] - df["inflation"]  # real policy rate (ex post)
last = df.iloc[-1]
first_positive = df.index[df["real"] > 0].min()

# 2. Chart
BLUE, ORANGE, INK, INK2 = "#257de0", "#e8590c", "#191919", "#666666"
fig, ax = plt.subplots(figsize=(10, 6.2), dpi=150)
fig.subplots_adjust(left=0.07, right=0.86, top=0.80, bottom=0.14)
# Shade on a daily grid so the shading follows the MPR steps and the inflation line exactly
days = pd.date_range(df.index[0], df.index[-1], freq="D")
mpr_d = df["mpr"].reindex(days, method="ffill")
infl_d = df["inflation"].reindex(days).interpolate("time")
for positive, color in ((True, BLUE), (False, ORANGE)):
    ax.fill_between(
        days,
        mpr_d,
        infl_d,
        where=(mpr_d > infl_d) == positive,
        color=color,
        alpha=0.10,
        lw=0,
        zorder=1,
        interpolate=True,
    )
ax.plot(df.index, df["mpr"], color=BLUE, lw=2.4, drawstyle="steps-post", zorder=3)
ax.plot(df.index, df["inflation"], color=ORANGE, lw=2.4, zorder=3)
for col, color, name in (("mpr", BLUE, "MPR"), ("inflation", ORANGE, "Inflation")):
    ax.text(
        df.index[-1] + (df.index[-1] - df.index[-2]) * 1.5,
        last[col],
        f"{name}\n{last[col]:.2f}%",
        color=color,
        fontsize=10.5,
        fontweight="bold",
        va="center",
    )
top = max(df["mpr"].max(), df["inflation"].max()) * 1.12
ax.set_ylim(0, top)
# NBS rebased the CPI (2024 = 100) in January 2025: part of that month's drop is the new method
rebase = pd.Timestamp("2025-01-01")
if df.index.min() < rebase <= df.index.max():
    ax.axvline(rebase, color="#9e9e9e", lw=1, ls=(0, (3, 3)), zorder=2)
    ax.text(
        rebase,
        top * 0.97,
        "  NBS rebased the CPI\n  (2024 = 100) in Jan 2025",
        fontsize=8.5,
        color=INK2,
        va="top",
    )
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
ax.grid(axis="y", color="#e6e6e6", lw=1, zorder=0)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color("#bdbdbd")
ax.tick_params(length=0, labelsize=9, colors=INK2)

fig.text(
    0.04, 0.93, "Interest rates vs inflation in Nigeria", fontsize=19, fontweight="bold", color=INK
)
subtitle = (
    f"Monetary Policy Rate and headline inflation (year-on-year), "
    f"{df.index[0]:%b %Y}–{df.index[-1]:%b %Y}. Shaded: MPR minus inflation"
)
fig.text(0.04, 0.885, subtitle, fontsize=11, color=INK2)
fig.text(
    0.04,
    0.04,
    "Source: CBN (Monetary Policy Rate), NBS (headline inflation) via naijastats  ·  pip install naijastats",
    fontsize=8.5,
    color=INK2,
)

# Optional: Datarayx Insight logo, bottom right (used for the gallery image)
logo_file = Path(__file__).resolve().parents[1] / "docs" / "assets" / "datarayx-logo.png"
if logo_file.exists():
    logo = mpimg.imread(logo_file)
    w = 0.2
    h = w * logo.shape[0] / logo.shape[1] * (10 / 6.2)
    lax = fig.add_axes([0.96 - w, 0.03, w, h])
    lax.imshow(logo)
    lax.axis("off")

fig.savefig("mpr-inflation.png", facecolor="white")
print(df.round(2).to_string())
print(
    f"Latest {df.index[-1]:%B %Y}: MPR {last['mpr']:.2f}%, inflation {last['inflation']:.2f}%, "
    f"real rate {last['real']:+.2f} pts; first positive month: {first_positive:%B %Y}"
)
