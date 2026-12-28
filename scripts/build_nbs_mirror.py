"""Build the nightly backup of the parsed NBS tables (see src/naijastats/_mirror.py).

    python scripts/build_nbs_mirror.py OUT_DIR

Reads the previous backup from OUT_DIR (if any), downloads only what is new from NBS (plus the
latest release, which NBS sometimes revises), and writes one CSV per table and manifest.json.
A table is replaced only if the new build passes basic checks; otherwise the previous good
copy is kept and the problem is recorded in the manifest. Run by .github/workflows/nbs-mirror.yml.
"""

from __future__ import annotations

import importlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

os.environ["NAIJASTATS_MIRROR"] = "0"  # build from NBS itself, never from the backup

import naijastats as ns
from naijastats import _http, _mirror

gdp_mod = importlib.import_module("naijastats.gdp")

# NBS is slow: give every request at least 2 minutes (users keep the normal 30 s default)
_original_get = _http._get


def _patient_get(url, params=None, timeout=_http.DEFAULT_TIMEOUT):
    return _original_get(url, params=params, timeout=max(timeout, 120))


_http._get = _patient_get
RETRY_AFTER_SECONDS = 600

KEYS = {
    "inflation": ["date", "measure"],
    "state_inflation": ["date", "state", "measure"],
    "food_national": ["date", "item"],
    "food_zone": ["date", "item", "zone"],
    "gdp_2019": ["date", "frequency", "prices", "sector"],
    "faac_state": ["date", "state", "item"],
    "faac_lgc": ["date", "state", "lgc", "item"],
}
GZIP = {"faac_state", "faac_lgc"}
DATE_COLUMNS = ["date", "shared"]


def path(out: Path, name: str) -> Path:
    return out / (f"{name}.csv.gz" if name in GZIP else f"{name}.csv")


def previous(out: Path, name: str) -> pd.DataFrame | None:
    f = path(out, name)
    if not f.exists():
        return None
    df = pd.read_csv(f)
    for col in DATE_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col])
    return df


def merge(old: pd.DataFrame | None, new: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """New figures replace old ones for the same keys (NBS revisions); old months are kept."""
    if old is None or old.empty:
        return new
    both = pd.concat([new, old], ignore_index=True)
    return both.drop_duplicates(keys, keep="first")


def since(old: pd.DataFrame | None) -> str:
    """First month to download: the latest month already held (re-read for revisions)."""
    if old is None or old.empty:
        return "2000-01"
    return old["date"].max().strftime("%Y-%m")


def backup_names(name: str, new: pd.DataFrame) -> pd.DataFrame:
    """The column names the backup uses, which older versions of naijastats also read."""
    return new.rename(columns={v: k for k, v in _mirror.RENAMED.get(name, {}).items()})


def build(name: str, old: pd.DataFrame | None) -> pd.DataFrame:
    if name == "inflation":
        return backup_names(name, ns.inflation())
    if name == "state_inflation":
        new = backup_names(name, ns.state_inflation(start=since(old)))
        return merge(old, new, KEYS[name])
    if name == "food_national":
        return merge(old, ns.food_prices(start=since(old)), KEYS[name])
    if name == "food_zone":
        return merge(old, ns.food_prices(start=since(old), level="zone"), KEYS[name])
    if name == "gdp_2019":
        return gdp_mod._nbs_frame()
    if name in ("faac_state", "faac_lgc"):
        level = name.split("_")[1]
        new = ns.faac(level=level, start=since(old))
        return merge(old, new, KEYS[name])
    raise ValueError(name)


def check(name: str, new: pd.DataFrame, old: pd.DataFrame | None) -> None:
    """Refuse a build that looks broken compared with the last good backup."""
    if new.empty:
        raise ValueError("empty table")
    missing = [k for k in KEYS[name] if k not in new.columns]
    if missing:
        raise ValueError(f"missing columns {missing}")
    if new.duplicated(KEYS[name]).any():
        raise ValueError("duplicate rows")
    if old is not None and not old.empty:
        if len(new) < 0.9 * len(old):
            raise ValueError(f"{len(new)} rows, down from {len(old)}")
        if new["date"].max() < old["date"].max():
            raise ValueError(f"latest period {new['date'].max():%Y-%m} is older than before")


def build_all(out: Path, manifest: dict, now: str, names: list[str]) -> list[str]:
    """Build the named tables; return those that failed (their previous copy is kept)."""
    failed = []
    for name in names:
        keys = KEYS[name]
        old = previous(out, name)
        try:
            new = build(name, old)
            new = new.sort_values(keys).reset_index(drop=True)
            check(name, new, old)
        except Exception as exc:  # noqa: BLE001 - keep the last good copy and carry on
            failed.append(name)
            entry = manifest.get(name, {})
            entry["last_error"] = f"{now}: {type(exc).__name__}: {str(exc)[:300]}"
            manifest[name] = entry
            print(f"!! {name}: kept previous backup ({type(exc).__name__}: {exc})")
            continue
        out_df = new.copy()
        for col in DATE_COLUMNS:
            if col in out_df.columns:
                out_df[col] = out_df[col].dt.strftime("%Y-%m-%d")
        out_df.to_csv(path(out, name), index=False, float_format="%.10g")
        manifest[name] = {
            "built": now,
            "rows": len(new),
            "latest": new["date"].max().strftime("%Y-%m"),
            "naijastats_version": ns.__version__,
        }
        print(f"== {name}: {len(new)} rows, latest {manifest[name]['latest']}")
    return failed


def main(out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    mf = out / "manifest.json"
    manifest = json.loads(mf.read_text()) if mf.exists() else {}
    now = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    failed = list(KEYS)
    for attempt in (1, 2):
        if attempt == 2:
            if not failed:
                break
            print(f"Retrying {', '.join(failed)} in {RETRY_AFTER_SECONDS // 60} minutes")
            time.sleep(RETRY_AFTER_SECONDS)
        failed = build_all(out, manifest, now, failed)
    manifest["_about"] = (
        "Nightly backup of naijastats' parsed NBS tables, used only when NBS is unreachable. "
        "Source: National Bureau of Statistics, Nigeria. See src/naijastats/_mirror.py."
    )
    mf.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    if failed:
        print("::warning::Kept the previous backup for: " + ", ".join(failed))
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "mirror/nbs")))
