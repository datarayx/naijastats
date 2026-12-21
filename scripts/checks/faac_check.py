# ruff: noqa
"""One-off check of the FAAC parser against every NBS release (run on GitHub)."""

import importlib, io, re
import pandas as pd
import naijastats as ns

faac = importlib.import_module("naijastats.faac")
food = importlib.import_module("naijastats.food")
nbs = importlib.import_module("naijastats.nbs")
known = {n for _, n in faac.ITEM_PATTERNS}
rel = ns.faac_releases()
print(rel[["resource_id", "filename"]].to_string())
summary, items, bad = [], {}, []
for _, r in rel.iterrows():
    for level in ("state", "lgc"):
        try:
            full = faac._load_release(r, level)
        except Exception as e:
            bad.append((r["filename"], level, repr(e)[:200]))
            continue
        for m_, df in full.groupby("month"):
            m = m_.strftime("%Y-%m")
            for it in df["item"].unique():
                items.setdefault((level, it), set()).add(df["label"][df["item"] == it].iloc[0][:50])
            if level == "state":
                summed = df.loc[df["item"] == "total_net", "value"].sum()
                summary.append(
                    (
                        m,
                        "state",
                        df["state"].nunique(),
                        round(summed / 1e9, 3),
                        sorted(set(df["state"]) - set(ns.states()["state"])),
                    )
                )
            else:
                n = df[["state", "lgc"]].drop_duplicates()
                counts = n.groupby("state").size()
                expected = {
                    "Abia": 17,
                    "Adamawa": 21,
                    "Akwa Ibom": 31,
                    "Anambra": 21,
                    "Bauchi": 20,
                    "Bayelsa": 8,
                    "Benue": 23,
                    "Borno": 27,
                    "Cross River": 18,
                    "Delta": 25,
                    "Ebonyi": 13,
                    "Edo": 18,
                    "Ekiti": 16,
                    "Enugu": 17,
                    "Federal Capital Territory": 6,
                    "Gombe": 11,
                    "Imo": 27,
                    "Jigawa": 27,
                    "Kaduna": 23,
                    "Kano": 44,
                    "Katsina": 34,
                    "Kebbi": 21,
                    "Kogi": 21,
                    "Kwara": 16,
                    "Lagos": 20,
                    "Nasarawa": 13,
                    "Niger": 25,
                    "Ogun": 20,
                    "Ondo": 18,
                    "Osun": 30,
                    "Oyo": 33,
                    "Plateau": 17,
                    "Rivers": 23,
                    "Sokoto": 23,
                    "Taraba": 16,
                    "Yobe": 17,
                    "Zamfara": 14,
                }
                diff = {
                    k: (counts.get(k, 0), v) for k, v in expected.items() if counts.get(k, 0) != v
                }
                print(m, "council count differences (got, expected):", diff or "none")
                summary.append(
                    (
                        m,
                        "lgc",
                        len(n),
                        n["state"].nunique(),
                        round(df.loc[df["item"] == "total_net", "value"].sum() / 1e9, 3),
                        sorted(set(df["state"]) - set(ns.states()["state"])),
                    )
                )
print("\nMONTH  LEVEL  N  sum_bn  printed_or_states  non-states")
for row in sorted(summary):
    print(*row)
print("\nITEMS:")
for (lvl, it), labs in sorted(items.items()):
    flag = "" if it in known or re.sub(r"_\d+$", "", it) in known else "  <-- UNMAPPED"
    print(f"{lvl:5} {it:28} {flag} {sorted(labs)[:2]}")
print("\nFAILURES:", bad)
