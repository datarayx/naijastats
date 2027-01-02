"""FAAC parsers, on small tables that copy the layouts found in the real OAGF workbooks."""

import importlib

import numpy as np
import pandas as pd
import pytest

import naijastats as ns
from naijastats._http import NaijaDataError

faac = importlib.import_module("naijastats.faac")

N = np.nan
TITLE = "Distribution of Revenue Allocation to State Governments by Federation Account Allocation Committee for the month of June, 2026 Shared in July, 2026"


def _state_table(offset=0, extra_rows=()):
    """Table III: title, numbering row, labels with a two-row 'Deductions' heading, ₦ row."""
    pad = [N] * offset
    rows = [
        pad + ["Office of the Accountant General of the Federation"] + [N] * 8,
        pad + [TITLE] + [N] * 8,
        pad + [N] * 9,
        pad + ["1", "2", "3", "4", "5", "6=4+5", "7", "8", "9=6-7+8"],
        pad
        + [
            "S/n",
            "Beneficiaries",
            "No. of LGCs",
            "Statutory Allocation",
            "13% Share of Derivation (Net)",
            "Gross Total",
            "Deductions",
            "Gross VAT Allocation",
            "Total Net Amount",
        ],
        pad + [N, N, N, N, N, N, "External Debt", N, N],
        pad + [N, N, N, "₦", "₦", "₦", "₦", "₦", "₦"],
        pad + [1, "ABIA", 17, 100.0, 10.0, 110.0, 5.0, 50.0, 155.0],
        pad + [2, "NASSARAWA", 13, 90.0, 0, 90.0, 0, 40.0, 130.0],
        pad + [3, "FCT ABUJA", 6, 80.0, 0, 80.0, 0, 30.0, 110.0],
        *[pad + list(r) for r in extra_rows],
        pad + [N, "Total", N, 270.0, 10.0, 280.0, 5.0, 120.0, 395.0],
    ]
    return pd.DataFrame(rows, dtype=object)


def test_state_table():
    df = faac._parse_states(_state_table())
    assert list(df.columns) == faac.COLUMNS["state"]
    assert set(df["date"]) == {pd.Timestamp("2026-06-01")} and set(df["shared"]) == {
        pd.Timestamp("2026-07-01")
    }
    assert set(df["state"]) == {"Abia", "Nasarawa", "Federal Capital Territory"}
    abia = df[df["state"] == "Abia"].set_index("item")["value"]
    assert abia.to_dict() == {
        "statutory": 100.0,
        "derivation": 10.0,
        "statutory_gross": 110.0,
        "deduction_external_debt": 5.0,
        "vat_gross": 50.0,
        "total_net": 155.0,
    }
    assert (
        df.loc[df["item"] == "deduction_external_debt", "label"].iloc[0]
        == "Deductions | External Debt"
    )
    assert "no_of_lgcs" not in set(df["item"])  # the council count is not money
    assert df.loc[df["item"] == "total_net", "value"].sum() == 395.0  # = the printed Total row


def test_state_table_shifted_and_odd_rows():
    # the March 2026 workbook starts one column further right; Aug 2024 lists "SOKU"
    df = faac._parse_states(
        _state_table(offset=1, extra_rows=[(4, "SOKU", N, 5.0, 0, 5.0, 0, 0, 5.0)])
    )
    assert "Soku" in set(df["state"])  # kept as published, not a state
    assert df.loc[(df["state"] == "Abia") & (df["item"] == "total_net"), "value"].item() == 155.0


def test_state_table_unrecognised():
    t = _state_table()
    t.iat[4, 8] = "Something Else"
    with pytest.raises(NaijaDataError, match="Total Net"):
        faac._parse_states(t)


def _lgc_table():
    """Table IV: two side-by-side blocks; a state split across them; Yobe's name on its 2nd row;
    a state cell reading 'EDO TOTAL'; subtotal rows."""
    hdr = [
        "S/n",
        "States",
        "S/n",
        "Local Government Councils",
        "Net Statutory Allocation",
        "Value Added Tax",
        "Total Net Allocation",
        N,
        N,
        "S/n",
        "State",
        "Local Government Councils",
        "Net Statutory Allocation",
        "Value Added Tax",
        "Total Net Allocation",
    ]
    title = [
        "Distribution of Revenue Allocation to Local Government Councils ... for the Month of May, 2026 Shared in June, 2026"
    ] + [N] * 14
    money = [N, N, N, N, "₦", "₦", "₦", N, N, N, N, N, "₦", "₦", "₦"]
    left = [
        [1, "ABIA", 1, "ABA NORTH", 10.0, 5.0, 15.0],
        [N, N, 2, "ABA SOUTH", 20.0, 6.0, 26.0],
        [N, "Total", N, N, 30.0, 11.0, 41.0],
        [2, "EDO TOTAL", 1, "AKOKO EDO", 7.0, 1.0, 8.0],
        [3, "KANO", 1, "AJINGI", 9.0, 2.0, 11.0],
    ]
    right = [
        [N, 3, 2, N, "ALBASU", 8.0, 2.0, 10.0],  # Kano continues in the second block
        [N, 4, 1, N, "BADE", 6.0, 1.0, 7.0],  # Yobe starts here, named on the next row
        [N, N, 2, "YOBE", "BURSARI", 5.0, 1.0, 6.0],
    ]
    rows = [title, [N] * 15, hdr, money]
    for i in range(max(len(left), len(right))):
        l = left[i] if i < len(left) else [N] * 7
        r = right[i] if i < len(right) else [N] * 8
        rows.append(l + r)
    return pd.DataFrame(rows, dtype=object)


def test_council_table():
    df = faac._parse_lgcs(_lgc_table())
    assert list(df.columns) == faac.COLUMNS["lgc"]
    councils = df[["state", "lgc"]].drop_duplicates()
    assert councils.groupby("state")["lgc"].apply(list).to_dict() == {
        "Abia": ["Aba North", "Aba South"],
        "Edo": ["Akoko Edo"],
        "Kano": ["Ajingi", "Albasu"],
        "Yobe": ["Bade", "Bursari"],
    }
    bade = df[df["lgc"] == "Bade"].set_index("item")["value"].to_dict()
    assert bade == {"statutory_net": 6.0, "vat": 1.0, "total_net": 7.0}
    assert set(df["date"]) == {pd.Timestamp("2026-05-01")}


def test_items_never_collide():
    labels = {
        3: "Augmentation of N200bn",
        4: "13% Derivation of Augmentation of N214bn",
        5: "Total Augmentation",
    }
    assert list(faac._items(labels).values()) == [
        "augmentation",
        "augmentation_2",
        "augmentation_3",
    ]
    assert faac._item("Electronic Money Transfer Levy (EMTL)") == "emtl"
    assert faac._item("Total Allocation") == "total_net"
    assert faac._item("Something New") == "something_new"


@pytest.fixture
def two_months(monkeypatch):
    def releases():
        return pd.DataFrame(
            {
                "title": ["FAAC June 2026", "FAAC May 2026"],
                "resource_id": [20, 10],
                "filename": ["b.zip", "a.zip"],
                "url": ["u2", "u1"],
            }
        )

    def load(rel, level):
        month = (
            pd.Timestamp("2026-06-01") if rel["resource_id"] == 20 else pd.Timestamp("2026-05-01")
        )
        df = faac._parse_states(_state_table()).assign(
            date=month, shared=month + pd.DateOffset(months=1)
        )
        return df.assign(_rid=rel["resource_id"])

    monkeypatch.setattr(faac, "faac_releases", releases)
    monkeypatch.setattr(faac, "_load_release", load)


def test_faac_latest_filters_and_wide(two_months):
    df = ns.faac()
    assert set(df["date"]) == {pd.Timestamp("2026-06-01")}
    both = ns.faac(start="2026-05", state=["abia", "Nasarawa"], item="total_net")
    assert len(both) == 4 and set(both["item"]) == {"total_net"}
    assert both.attrs["release"] == "FAAC June 2026; FAAC May 2026"
    # June's file is opened to get to May's, but no figure comes from it
    assert ns.faac(end="2026-05", start="2026-05").attrs["release"] == "FAAC May 2026"
    wide = ns.faac(start="2026-05", wide=True)
    assert {"date", "shared", "state", "total_net", "vat_gross"} <= set(wide.columns)
    assert len(wide) == 6
    with pytest.raises(ValueError):
        ns.faac(level="county")
