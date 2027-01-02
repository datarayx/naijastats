"""Source details attached to every table, in ``df.attrs``.

A function decorated with :func:`with_source` returns its table with these entries:

* ``title``, ``publisher``, ``source_url``, ``terms``: from ``SOURCES``, unless the function calls
  :func:`describe` to be more exact.
* ``retrieved``: the day (UTC, ``"2027-01-02"``) the figures were downloaded from the publisher. For
  several files or a cached copy, the oldest download. None for tables bundled with naijastats.
* ``release``: the publisher's release or report, where there is one; several are joined by "; ".
* ``backup``: when the nightly NBS backup was taken, if it was used.

``retrieved`` is a day, not a time, on purpose: ``pandas.concat`` keeps ``attrs`` only when they are
equal, and ``to_usd()`` and ``deflate()`` read ``attrs["frequency"]`` from the joined table.
"""

from __future__ import annotations

import functools
from contextvars import ContextVar
from datetime import datetime, timezone

from naijastats.sources import SOURCES


class _Record:
    """What one call to a public function has used so far."""

    def __init__(self):
        self.days: list[str] = []
        self.releases: list[str] = []
        self.details: dict = {}


_current: ContextVar[_Record | None] = ContextVar("naijastats_record", default=None)


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def downloaded(timestamp: float | None = None) -> None:
    """Note a download: made just now, or at ``timestamp`` if it comes from the disk cache."""
    record = _current.get()
    if record is not None:
        record.days.append(
            _today()
            if timestamp is None
            else datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y-%m-%d")
        )


def describe(**details) -> None:
    """Replace details from ``SOURCES`` for the table being built, e.g. ``publisher=``."""
    record = _current.get()
    if record is not None:
        record.details.update(details)


def used_release(*titles: str) -> None:
    """Note the publisher's release(s) the figures come from."""
    record = _current.get()
    if record is not None:
        record.releases += [t for t in dict.fromkeys(titles) if t not in record.releases]


def start_again() -> None:
    """Forget what was noted: the source failed and the backup is used instead."""
    record = _current.get()
    if record is not None:
        record.__init__()


def remembered(maxsize: int):
    """``lru_cache`` that also remembers the day of each download."""

    def decorate(func):
        @functools.lru_cache(maxsize=maxsize)
        def cached(*args):
            record = _Record()
            token = _current.set(record)
            try:
                return func(*args), record.days
            finally:
                _current.reset(token)

        @functools.wraps(func)
        def wrapper(*args):
            result, days = cached(*args)
            record = _current.get()
            if record is not None:
                record.days += days
            return result

        wrapper.cache_clear = cached.cache_clear
        return wrapper

    return decorate


def with_source(name: str, **details):
    """Attach the details of ``SOURCES[name]`` to the table a function returns.

    Put it closest to the function, under ``renamed_options``. It adds one level to the call
    stack, which the ``stacklevel`` of warnings raised inside the function has to count.
    """
    source = SOURCES[name]
    fixed = {
        "title": source["dataset"],
        "publisher": source["publisher"],
        "source_url": source["url"],
        "terms": source["terms"],
    } | details

    def decorate(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            outer, record = _current.get(), _Record()
            token = _current.set(record)
            try:
                df = func(*args, **kwargs)
            finally:
                _current.reset(token)
                if outer is not None:
                    outer.days += record.days
            attrs = {**df.attrs, **fixed, "retrieved": min(record.days, default=None)}
            if record.releases:
                attrs["release"] = "; ".join(record.releases)
            df.attrs = attrs | record.details
            return df

        return wrapper

    return decorate
