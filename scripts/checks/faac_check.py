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
    content = nbs._download(r["url"])
    for data, name in food._excels(content, r["filename"]):
        book = pd.ExcelFile(io.BytesIO(data))
        for level in ("state", "lgc"):
            try:
                raw = pd.read_excel(book, sheet_name=faac._sheet(book, level), header=None, dtype=object)
                df = (faac._parse_states if level == "state" else faac._parse_lgcs)(raw)
            except Exception as e:
                bad.append((name, level, repr(e)[:200])); continue
            for it in df["item"].unique():
                items.setdefault((level, it), set()).add(df["label"][df["item"] == it].iloc[0][:50])
            m = df["month"].iloc[0].strftime("%Y-%m")
            if level == "state":
                # compare with the Total row as printed
                hits = [(i, c) for i in range(len(raw)) for c in range(raw.shape[1]) if faac._t(raw.iat[i, c]).upper() == "ABIA"]
                _, nc = hits[0]
                trow = next(i for i in range(len(raw)) if faac._t(raw.iat[i, nc]).lower().startswith("total"))
                tn_label = df.loc[df["item"] == "total_net", "label"].iloc[0]
                tn_col = None
                lab = {}
                hdr = raw.iloc[max(0, hits[0][0] - 4):hits[0][0]]
                for c in range(nc + 1, raw.shape[1]):
                    parts = [faac._t(v) for v in hdr.iloc[:, c] if faac._t(v) and faac._t(v) != "₦" and not faac._FORMULA.match(faac._t(v))]
                    if " | ".join(parts) == tn_label: tn_col = c
                printed = faac._number(raw.iat[trow, tn_col])
                summed = df.loc[df["item"] == "total_net", "value"].sum()
                summary.append((m, "state", df["state"].nunique(), round(summed / 1e9, 3), round(printed / 1e9, 3), sorted(set(df["state"]) - set(ns.states()["state"]))))
            else:
                n = df[["state", "lgc"]].drop_duplicates()
                summary.append((m, "lgc", len(n), n["state"].nunique(), round(df.loc[df["item"] == "total_net", "value"].sum() / 1e9, 3), sorted(set(df["state"]) - set(ns.states()["state"]))))
print("\nMONTH  LEVEL  N  sum_bn  printed_or_states  non-states")
for row in sorted(summary): print(*row)
print("\nITEMS:")
for (lvl, it), labs in sorted(items.items()):
    flag = "" if it in known or re.sub(r"_\d+$", "", it) in known else "  <-- UNMAPPED"
    print(f"{lvl:5} {it:28} {flag} {sorted(labs)[:2]}")
print("\nFAILURES:", bad)
