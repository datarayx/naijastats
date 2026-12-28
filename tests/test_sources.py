import naijastats as ns

REQUIRED = {"function", "dataset", "publisher", "url", "terms", "status"}


def test_every_public_data_function_has_a_source():
    listed = set(ns.sources()["function"])
    for fn in (
        "exchange_rates",
        "world_bank",
        "states",
        "inflation",
        "state_inflation",
        "load_table",
    ):
        assert fn in listed and hasattr(ns, fn)


def test_required_fields_present_and_filled():
    df = ns.sources()
    assert REQUIRED <= set(df.columns)
    assert df[list(REQUIRED)].notna().all().all()
    assert (df["url"].str.startswith("https://")).all()


def test_status_filter():
    ready = ns.sources(status="ready")
    assert set(ready["status"]) == {"ready"}
    assert {"inflation", "state_inflation"} <= set(ready["function"])
    assert "food_prices" in set(ready["function"])
    assert ns.sources(status="planned").empty
