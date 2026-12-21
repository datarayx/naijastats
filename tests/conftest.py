import pytest

CBN_SAMPLE = [
    {
        "id": 1,
        "currency": "US DOLLAR",
        "ratedate": "2026-11-17",
        "buyingrate": "1354.8036",
        "centralrate": "1355.3036",
        "sellingrate": "1355.8036",
    },
    {
        "id": 2,
        "currency": "EURO",
        "ratedate": "2026-11-17",
        "buyingrate": "1487.7098",
        "centralrate": "1488.2589",
        "sellingrate": "1488.8079",
    },
    {
        "id": 3,
        "currency": "US DOLLAR",
        "ratedate": "2026-11-18",
        "buyingrate": "1362.2331",
        "centralrate": "1362.7331",
        "sellingrate": "1363.2331",
    },
    {
        "id": 4,
        "currency": "EURO",
        "ratedate": "2026-11-18",
        "buyingrate": "1494.5059",
        "centralrate": "1495.0545",
        "sellingrate": "1495.6030",
    },
    # duplicate row, as sometimes appears in the feed
    {
        "id": 5,
        "currency": "US DOLLAR",
        "ratedate": "2026-11-18",
        "buyingrate": "1362.2331",
        "centralrate": "1362.7331",
        "sellingrate": "1363.2331",
    },
]

WB_SAMPLE = [
    {"page": 1, "pages": 1, "per_page": 20000, "total": 3},
    [
        {
            "indicator": {"id": "FP.CPI.TOTL.ZG", "value": "Inflation, consumer prices (annual %)"},
            "country": {"id": "NG", "value": "Nigeria"},
            "countryiso3code": "NGA",
            "date": "2025",
            "value": 23.01,
        },
        {
            "indicator": {"id": "FP.CPI.TOTL.ZG", "value": "Inflation, consumer prices (annual %)"},
            "country": {"id": "NG", "value": "Nigeria"},
            "countryiso3code": "NGA",
            "date": "2024",
            "value": 33.24,
        },
        {
            "indicator": {"id": "FP.CPI.TOTL.ZG", "value": "Inflation, consumer prices (annual %)"},
            "country": {"id": "NG", "value": "Nigeria"},
            "countryiso3code": "NGA",
            "date": "2023",
            "value": None,
        },
    ],
]


@pytest.fixture
def fake_get(monkeypatch):
    """Patch get_json in each module to return a canned payload; records calls."""
    calls = []

    def install(module, payload):
        def _fake(url, params=None, timeout=30):
            calls.append((url, params))
            return payload

        monkeypatch.setattr(module, "get_json", _fake)
        return calls

    return install


@pytest.fixture(autouse=True)
def _no_nbs_backup(monkeypatch):
    """Tests see NBS failures directly: the nightly backup would hide a broken parser.
    Tests of the backup itself switch it back on."""
    monkeypatch.setenv("NAIJASTATS_MIRROR", "0")
