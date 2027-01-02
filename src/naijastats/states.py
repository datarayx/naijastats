"""Reference data: Nigeria's 36 states and the FCT, with capitals,
geopolitical zones and ISO 3166-2 codes. Works offline."""

from __future__ import annotations

import pandas as pd

from naijastats._provenance import with_source

# (state, capital, zone, iso_code)
_STATES = [
    ("Abia", "Umuahia", "South East", "NG-AB"),
    ("Adamawa", "Yola", "North East", "NG-AD"),
    ("Akwa Ibom", "Uyo", "South South", "NG-AK"),
    ("Anambra", "Awka", "South East", "NG-AN"),
    ("Bauchi", "Bauchi", "North East", "NG-BA"),
    ("Bayelsa", "Yenagoa", "South South", "NG-BY"),
    ("Benue", "Makurdi", "North Central", "NG-BE"),
    ("Borno", "Maiduguri", "North East", "NG-BO"),
    ("Cross River", "Calabar", "South South", "NG-CR"),
    ("Delta", "Asaba", "South South", "NG-DE"),
    ("Ebonyi", "Abakaliki", "South East", "NG-EB"),
    ("Edo", "Benin City", "South South", "NG-ED"),
    ("Ekiti", "Ado-Ekiti", "South West", "NG-EK"),
    ("Enugu", "Enugu", "South East", "NG-EN"),
    ("Federal Capital Territory", "Abuja", "North Central", "NG-FC"),
    ("Gombe", "Gombe", "North East", "NG-GO"),
    ("Imo", "Owerri", "South East", "NG-IM"),
    ("Jigawa", "Dutse", "North West", "NG-JI"),
    ("Kaduna", "Kaduna", "North West", "NG-KD"),
    ("Kano", "Kano", "North West", "NG-KN"),
    ("Katsina", "Katsina", "North West", "NG-KT"),
    ("Kebbi", "Birnin Kebbi", "North West", "NG-KE"),
    ("Kogi", "Lokoja", "North Central", "NG-KO"),
    ("Kwara", "Ilorin", "North Central", "NG-KW"),
    ("Lagos", "Ikeja", "South West", "NG-LA"),
    ("Nasarawa", "Lafia", "North Central", "NG-NA"),
    ("Niger", "Minna", "North Central", "NG-NI"),
    ("Ogun", "Abeokuta", "South West", "NG-OG"),
    ("Ondo", "Akure", "South West", "NG-ON"),
    ("Osun", "Osogbo", "South West", "NG-OS"),
    ("Oyo", "Ibadan", "South West", "NG-OY"),
    ("Plateau", "Jos", "North Central", "NG-PL"),
    ("Rivers", "Port Harcourt", "South South", "NG-RI"),
    ("Sokoto", "Sokoto", "North West", "NG-SO"),
    ("Taraba", "Jalingo", "North East", "NG-TA"),
    ("Yobe", "Damaturu", "North East", "NG-YO"),
    ("Zamfara", "Gusau", "North West", "NG-ZA"),
]

ZONES = ["North Central", "North East", "North West", "South East", "South South", "South West"]


@with_source("states")
def states(zone: str | None = None) -> pd.DataFrame:
    """The 36 states and FCT. Optionally filter to one geopolitical zone."""
    df = pd.DataFrame(_STATES, columns=["state", "capital", "zone", "iso_code"])
    if zone is not None:
        known = {z.lower(): z for z in ZONES}
        key = " ".join(str(zone).lower().replace("-", " ").split())
        if key not in known:
            raise ValueError(f"Unknown zone {zone!r}. Choose from: {', '.join(ZONES)}")
        df = df[df["zone"] == known[key]].reset_index(drop=True)
    return df


@with_source("states")
def zones() -> pd.DataFrame:
    """The six geopolitical zones with the number of states in each (FCT counted in North Central)."""
    return (
        states()
        .groupby("zone", as_index=False)
        .agg(n_states=("state", "size"))
        .sort_values("zone")
        .reset_index(drop=True)
    )
