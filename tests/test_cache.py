import os

import pytest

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
