"""Shared HTTP helpers: one session, sensible timeouts, retries, clear errors."""

from __future__ import annotations

from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USER_AGENT = "naijastats (+https://pypi.org/project/naijastats/)"
DEFAULT_TIMEOUT = 30


class NaijaDataError(RuntimeError):
    """Raised when a data source cannot be reached or returns something unexpected."""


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
        raise NaijaDataError(f"Could not fetch {url}: {exc}") from exc
    return resp


def get_json(url: str, params: dict[str, Any] | None = None, timeout: int = DEFAULT_TIMEOUT) -> Any:
    resp = _get(url, params=params, timeout=timeout)
    try:
        return resp.json()
    except ValueError as exc:
        raise NaijaDataError(f"{url} did not return JSON") from exc


def get_text(url: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    return _get(url, timeout=timeout).text


def get_bytes(url: str, timeout: int = 120) -> bytes:
    return _get(url, timeout=timeout).content
