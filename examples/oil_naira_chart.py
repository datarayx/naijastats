"""Gallery example: oil and the naira since 2006.

Three panels on one timeline: the Bonny Light oil price, Nigeria's oil production, and the
official naira-dollar rate. Shaded bands mark the oil price crashes of 2008-09, 2014-16 and 2020.

Run:  python examples/oil_naira_chart.py   (needs matplotlib: pip install matplotlib)
Writes oil-naira.png in the current folder.
"""

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import pandas as pd

import naijastats as ns

# 1. Data: monthly oil (CBN) and the monthly average official naira rate (CBN daily archive)
oil = ns.crude_oil().set_index("date")
usd = ns.exchange_rates("USD", start="2006-01-01")
usd = usd[~usd["suspect"]]  # drop likely keying errors in CBN's daily figures
naira = usd.set_index("date")["central"].resample("MS").mean().rename("naira")
df = oil.join(naira, how="inner").dropna()
last = df.iloc[-1]

# Oil price crashes (peak to trough, monthly Bonny Light)
CRASHES = [("2008-07-01", "2009-02-01"), ("2014-06-01", "2016-01-01"), ("2020-01-01", "2020-04-01")]

# 2. Chart
GREEN, AMBER, BLUE, INK, INK2 = "#1a9850", "#d97706", "#257de0", "#191919", "#666666"
panels = [
    ("price", "Oil price, Bonny Light (US$ per barrel)", AMBER, "${:,.0f}"),
    ("production", "Nigeria's oil production (million barrels per day)", GREEN, "{:.2f}m"),
    ("naira", "Naira per US dollar, official rate (monthly average)", BLUE, "₦{:,.0f}"),
]
fig, axes = plt.subplots(3, 1, figsize=(10, 9), dpi=150, sharex=True)
fig.subplots_adjust(left=0.08, right=0.88, top=0.86, bottom=0.08, hspace=0.38)
for ax, (col, title, color, fmt) in zip(axes, panels):
    for a, b in CRASHES:
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color="#9e9e9e", alpha=0.12, lw=0)
    ax.plot(df.index, df[col], color=color, lw=2)
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=6)
    ax.text(
        df.index[-1] + pd.Timedelta(days=60),
        last[col],
        fmt.format(last[col]),
        color=color,
        fontsize=10.5,
        fontweight="bold",
        va="center",
    )
    ax.set_ylim(0, df[col].max() * 1.12)
    ax.grid(axis="y", color="#e6e6e6", lw=1)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")
    ax.tick_params(length=0, labelsize=9, colors=INK2)
axes[0].text(
    pd.Timestamp("2014-06-01"),
    df["price"].max() * 1.04,
    "oil price crashes (shaded)",
    fontsize=8.5,
    color=INK2,
)
axes[-1].xaxis.set_major_locator(mdates.YearLocator(2))
axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

fig.text(0.04, 0.95, "Oil and the naira", fontsize=20, fontweight="bold", color=INK)
fig.text(
    0.04,
    0.915,
    f"Monthly, {df.index[0]:%b %Y}–{df.index[-1]:%b %Y}. Each oil price crash was followed "
    "by a weaker naira",
    fontsize=11,
    color=INK2,
)
fig.text(
    0.04,
    0.025,
    "Source: Central Bank of Nigeria via naijastats  ·  pip install naijastats",
    fontsize=8.5,
    color=INK2,
)

# Optional: Datarayx Insight logo, bottom right (used for the gallery image)
logo_file = Path(__file__).resolve().parents[1] / "docs" / "assets" / "datarayx-logo.png"
if logo_file.exists():
    logo = mpimg.imread(logo_file)
    w = 0.2
    h = w * logo.shape[0] / logo.shape[1] * (10 / 9)
    lax = fig.add_axes([0.96 - w, 0.012, w, h])
    lax.imshow(logo)
    lax.axis("off")

fig.savefig("oil-naira.png", facecolor="white")
summary = df.resample("YS").mean().round(2)
print(summary.to_string())
print(
    f"Latest {df.index[-1]:%B %Y}: oil ${last['price']:.2f}, production "
    f"{last['production']:.2f} mbpd, naira {last['naira']:.2f} per $"
)
