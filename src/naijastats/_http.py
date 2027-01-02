"""Shared HTTP helpers: one session, sensible timeouts, retries, clear errors."""

from __future__ import annotations

import hashlib
import io
import json
import os
import time
import warnings
import zipfile
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from naijastats import _provenance

USER_AGENT = "naijastats (+https://pypi.org/project/naijastats/)"
DEFAULT_TIMEOUT = 30


class NaijaDataError(RuntimeError):
    """Raised when a data source cannot be reached or returns something unexpected."""


class SourceUnreachableError(NaijaDataError):
    """The source did not answer: no connection, a timeout or a server error."""


_session: requests.Session | None = None


def session() -> requests.Session:
    global _session
    if _session is None:
        s = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
        )
        s.mount("https://", HTTPAdapter(max_retries=retry))
        s.headers["User-Agent"] = USER_AGENT
        _session = s
    return _session


def _get(url: str, params: dict[str, Any] | None = None, timeout: int = DEFAULT_TIMEOUT):
    try:
        resp = session().get(url, params=params, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as exc:
        # 404 or 410: the site is up, but this address has gone
        gone = getattr(exc.response, "status_code", None) in (404, 410)
        error = NaijaDataError if gone else SourceUnreachableError
        raise error(f"Could not fetch {url}: {exc}") from exc
    return resp


# --------------------------------------------------------------------------- disk cache
# Off unless the user calls ns.set_cache_dir(...) or sets NAIJASTATS_CACHE_DIR.

_cache: dict[str, Any] = {
    "dir": Path(os.environ["NAIJASTATS_CACHE_DIR"]).expanduser()
    if os.environ.get("NAIJASTATS_CACHE_DIR")
    else None,
    "max_age_hours": float(os.environ.get("NAIJASTATS_CACHE_MAX_AGE_HOURS", "24")),
}


class StaleCacheWarning(UserWarning):
    """A source could not be reached, so an older cached copy was used."""


def _cache_key(url: str, params: dict[str, Any] | None) -> str:
    full = url + ("?" + urlencode(sorted(params.items())) if params else "")
    return hashlib.sha256(full.encode()).hexdigest()


def _fetch(
    url: str, params: dict[str, Any] | None, timeout: int, parse: Callable[[bytes], Any]
) -> Any:
    """Download and parse, using the disk cache when it is switched on."""
    folder: Path | None = _cache["dir"]
    if folder is None:
        result = parse(_get(url, params=params, timeout=timeout).content)
        _provenance.downloaded()
        return result

    key = _cache_key(url, params)
    body, meta = folder / f"{key}.bin", folder / f"{key}.json"
    if body.exists():
        age_hours = max(time.time() - body.stat().st_mtime, 0) / 3600
        if age_hours < _cache["max_age_hours"]:
            try:
                result = parse(body.read_bytes())
                _provenance.downloaded(body.stat().st_mtime)
                return result
            except NaijaDataError:
                pass  # a damaged cache file: fetch again
    try:
        content = _get(url, params=params, timeout=timeout).content
        result = parse(content)  # only cache what parses
    except NaijaDataError as exc:
        if body.exists():
            try:
                saved = parse(body.read_bytes())
            except NaijaDataError:
                raise exc from None  # the saved copy is damaged too
            fetched = datetime.fromtimestamp(body.stat().st_mtime, tz=timezone.utc).strftime(
                "%Y-%m-%d %H:%M UTC"
            )
            warnings.warn(
                (
                    f"Could not reach {url} ({exc.__cause__ or exc})"
                    if isinstance(exc, SourceUnreachableError)
                    else f"{url} did not return the expected data ({exc})"
                )
                + f"; using the cached copy from {fetched}.",
                StaleCacheWarning,
                stacklevel=5,
            )
            _provenance.downloaded(body.stat().st_mtime)
            return saved
        raise
    folder.mkdir(parents=True, exist_ok=True)
    tmp = body.with_suffix(".tmp")
    tmp.write_bytes(content)
    tmp.replace(body)
    meta.write_text(
        json.dumps(
            {
                "url": url,
                "params": params,
                "fetched": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
        )
    )
    _provenance.downloaded()
    return result


def _parse_json(url: str) -> Callable[[bytes], Any]:
    def parse(content: bytes) -> Any:
        try:
            return json.loads(content.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise NaijaDataError(f"{url} did not return JSON") from exc

    return parse


def _parse_text(content: bytes) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("cp1252", errors="replace")


def get_json(url: str, params: dict[str, Any] | None = None, timeout: int = DEFAULT_TIMEOUT) -> Any:
    return _fetch(url, params, timeout, _parse_json(url))


def _reject_web_page(text: str) -> None:
    if text.lstrip("\ufeff \t\r\n").startswith("<"):
        raise NaijaDataError("a web page came back instead of data")


def get_text(
    url: str,
    timeout: int = DEFAULT_TIMEOUT,
    check: Callable[[str], None] = _reject_web_page,
) -> str:
    """Download text. ``check`` raises NaijaDataError for content that must not be cached; the
    default refuses web pages, so a caller that wants a page passes its own."""

    def parse(content: bytes) -> str:
        text = _parse_text(content)
        try:
            check(text)
        except NaijaDataError as exc:
            raise NaijaDataError(f"Unexpected response from {url}: {exc}") from exc
        return text

    return _fetch(url, None, timeout, parse)


def get_bytes(url: str, timeout: int = 120) -> bytes:
    """Download a ZIP, Excel or gzip file. Anything else, such as a maintenance page or a
    half-finished ZIP, raises NaijaDataError and is not cached."""

    def parse(content: bytes) -> bytes:
        if content.startswith((b"\xd0\xcf\x11\xe0", b"\x1f\x8b")) or zipfile.is_zipfile(
            io.BytesIO(content)
        ):
            return content
        raise NaijaDataError(f"{url} did not return a complete ZIP, Excel or gzip file")

    return _fetch(url, None, timeout, parse)
