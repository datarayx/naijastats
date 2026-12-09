"""Optional local disk cache, for offline work, classrooms and repeated analysis.

Off by default. Switch it on with ``ns.set_cache_dir("~/.naijastats")`` (or the environment
variable ``NAIJASTATS_CACHE_DIR``). Then every download is saved to that folder and reused until
it is older than ``max_age_hours`` (default 24). If a source cannot be reached, the latest cached
copy is used with a warning, so a notebook keeps working without internet.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pandas as pd

from naijastats import _http
from naijastats._http import StaleCacheWarning

__all__ = ["StaleCacheWarning", "cache_info", "clear_cache", "set_cache_dir"]


def set_cache_dir(
    path: str | os.PathLike | None = "~/.naijastats", max_age_hours: float = 24
) -> Path | None:
    """Turn the disk cache on (or off with ``None``).

    Parameters
    ----------
    path : str or path, optional
        Folder for cached downloads; created if needed. ``None`` switches the cache off.
        Default: ``~/.naijastats``.
    max_age_hours : float, default 24
        Reuse a cached download until it is this old; after that, fetch a fresh copy. Use
        ``float("inf")`` to never refresh (fully offline), or ``0`` to always refresh while still
        keeping a copy for when the source is unreachable.

    Returns
    -------
    pathlib.Path or None
        The cache folder in use.
    """
    if max_age_hours < 0:
        raise ValueError("max_age_hours must be 0 or more")
    folder = None if path is None else Path(path).expanduser().resolve()
    if folder is not None:
        folder.mkdir(parents=True, exist_ok=True)
    _http._cache["dir"] = folder
    _http._cache["max_age_hours"] = float(max_age_hours)
    return folder


def cache_info() -> pd.DataFrame:
    """What is in the cache: ``url, fetched, size_mb, age_hours``, newest first."""
    folder = _http._cache["dir"]
    cols = ["url", "fetched", "size_mb", "age_hours"]
    if folder is None or not folder.exists():
        return pd.DataFrame(columns=cols)
    rows = []
    now = time.time()
    for body in folder.glob("*.bin"):
        meta = body.with_suffix(".json")
        url = json.loads(meta.read_text()).get("url") if meta.exists() else None
        mtime = body.stat().st_mtime
        rows.append(
            {
                "url": url,
                "fetched": pd.Timestamp(mtime, unit="s"),
                "size_mb": round(body.stat().st_size / 1e6, 3),
                "age_hours": round((now - mtime) / 3600, 2),
            }
        )
    if not rows:
        return pd.DataFrame(columns=cols)
    return (
        pd.DataFrame(rows, columns=cols)
        .sort_values("fetched", ascending=False)
        .reset_index(drop=True)
    )


def clear_cache() -> int:
    """Delete every cached download. Returns the number of downloads removed."""
    folder = _http._cache["dir"]
    if folder is None or not folder.exists():
        return 0
    n = 0
    for f in folder.iterdir():
        if f.suffix in (".bin", ".json", ".tmp"):
            if f.suffix == ".bin":
                n += 1
            f.unlink()
    return n
