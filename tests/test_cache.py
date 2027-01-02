import io
import os
import zipfile

import pytest
import requests

import naijastats as ns
from naijastats import _http
from naijastats._http import NaijaDataError, get_json


class _Resp:
    def __init__(self, content):
        self.content = content


@pytest.fixture
def net(monkeypatch, tmp_path):
    """Fake network: serve `state['payload']`, or fail when it is None. Restores cache settings."""
    saved = dict(_http._cache)
    state = {"payload": b'[{"a": 1}]', "calls": 0}

    def fake_get(url, params=None, timeout=30):
        state["calls"] += 1
        if state["payload"] is None:
            raise NaijaDataError(f"Could not fetch {url}: offline")
        return _Resp(state["payload"])

    monkeypatch.setattr(_http, "_get", fake_get)
    _http._cache.update({"dir": None, "max_age_hours": 24.0})
    yield state, tmp_path / "cache"
    _http._cache.clear()
    _http._cache.update(saved)


def test_off_by_default(net):
    state, folder = net
    get_json("https://x.test/a")
    get_json("https://x.test/a")
    assert state["calls"] == 2
    assert not folder.exists()
    assert ns.cache_info().empty and ns.clear_cache() == 0


def test_reuses_cached_download(net):
    state, folder = net
    assert ns.set_cache_dir(folder) == folder.resolve()
    assert get_json("https://x.test/a") == [{"a": 1}]
    assert get_json("https://x.test/a") == [{"a": 1}]
    assert state["calls"] == 1
    info = ns.cache_info()
    assert info["url"].tolist() == ["https://x.test/a"]
    assert list(info.columns) == ["url", "fetched", "size_mb", "age_hours"]


def test_params_are_part_of_the_key(net):
    state, folder = net
    ns.set_cache_dir(folder)
    get_json("https://x.test/a", params={"page": 1})
    get_json("https://x.test/a", params={"page": 2})
    assert state["calls"] == 2


def test_expired_copy_is_refreshed(net):
    state, folder = net
    ns.set_cache_dir(folder, max_age_hours=1)
    get_json("https://x.test/a")
    body = next(folder.glob("*.bin"))
    old = body.stat().st_mtime - 2 * 3600
    os.utime(body, (old, old))
    state["payload"] = b'[{"a": 2}]'
    assert get_json("https://x.test/a") == [{"a": 2}]
    assert state["calls"] == 2


def test_offline_falls_back_to_cache_with_warning(net):
    state, folder = net
    ns.set_cache_dir(folder, max_age_hours=0)  # always try the source first
    get_json("https://x.test/a")
    state["payload"] = None  # source unreachable
    with pytest.warns(ns.StaleCacheWarning, match="cached copy"):
        assert get_json("https://x.test/a") == [{"a": 1}]


def test_offline_without_cache_raises(net):
    state, folder = net
    ns.set_cache_dir(folder)
    state["payload"] = None
    with pytest.raises(NaijaDataError):
        get_json("https://x.test/a")


def test_bad_response_is_not_cached(net):
    state, folder = net
    ns.set_cache_dir(folder)
    state["payload"] = b"<html>maintenance</html>"
    with pytest.raises(NaijaDataError, match="did not return JSON"):
        get_json("https://x.test/a")
    assert not list(folder.glob("*.bin"))


def test_clear_and_switch_off(net):
    _, folder = net
    ns.set_cache_dir(folder)
    get_json("https://x.test/a")
    get_json("https://x.test/b")
    assert ns.clear_cache() == 2
    assert not list(folder.iterdir())
    assert ns.set_cache_dir(None) is None
    get_json("https://x.test/a")
    assert not list(folder.iterdir())


def test_bad_max_age(net):
    with pytest.raises(ValueError):
        ns.set_cache_dir(net[1], max_age_hours=-1)


# --------------------------------------------------------------------------- maintenance pages

PAGE = b"\n<!DOCTYPE html><html><body>Site under maintenance</body></html>"


def _zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("table.xlsx", "data")
    return buf.getvalue()


@pytest.mark.parametrize("bad", [PAGE, _zip()[:-10], b""])
def test_maintenance_page_never_replaces_a_saved_file(net, bad):
    state, folder = net
    ns.set_cache_dir(folder, max_age_hours=0)
    good = state["payload"] = _zip()
    assert _http.get_bytes("https://x.test/f") == good
    state["payload"] = bad
    with pytest.warns(ns.StaleCacheWarning, match="did not return the expected data"):
        assert _http.get_bytes("https://x.test/f") == good
    state["payload"] = None
    with pytest.warns(ns.StaleCacheWarning):
        assert _http.get_bytes("https://x.test/f") == good


def test_inflation_recovers_once_maintenance_ends(net):
    state, folder = net
    ns.set_cache_dir(folder)
    state["payload"] = PAGE
    for calls in (1, 2):  # nothing was saved, so NBS is asked again
        with pytest.raises(NaijaDataError, match="did not list any files"):
            ns.inflation()
        assert state["calls"] == calls
    assert not list(folder.glob("*.bin"))


def test_web_page_instead_of_csv_is_refused(net):
    state, _ = net
    state["payload"] = PAGE
    with pytest.raises(NaijaDataError, match="web page"):
        _http.get_text("https://x.test/a.csv")


def test_page_saved_by_an_older_version_is_replaced(net):
    state, folder = net
    ns.set_cache_dir(folder)
    state["payload"] = good = _zip()
    _http.get_bytes("https://x.test/f")
    next(folder.glob("*.bin")).write_bytes(PAGE)
    assert _http.get_bytes("https://x.test/f") == good
    next(folder.glob("*.bin")).write_bytes(PAGE)
    state["payload"] = None
    with pytest.raises(NaijaDataError, match="offline"):
        _http.get_bytes("https://x.test/f")


@pytest.mark.parametrize(("status", "unreachable"), [(503, True), (404, False), (None, True)])
def test_down_and_missing_are_different_errors(monkeypatch, status, unreachable):
    class Session:
        def get(self, url, **kwargs):
            if status is None:
                raise requests.ConnectionError("no route")
            resp = requests.Response()
            resp.status_code = status
            return resp

    monkeypatch.setattr(_http, "session", Session)
    with pytest.raises(NaijaDataError) as err:
        _http._get("https://x.test/a")
    assert isinstance(err.value, _http.SourceUnreachableError) is unreachable


def test_zero_hours_always_tries_the_source(net):
    """Even if the file looks newer than now: clocks differ, and Windows rounds the time."""
    state, folder = net
    ns.set_cache_dir(folder, max_age_hours=0)
    get_json("https://x.test/a")
    body = next(folder.glob("*.bin"))
    later = body.stat().st_mtime + 60
    os.utime(body, (later, later))
    get_json("https://x.test/a")
    assert state["calls"] == 2
