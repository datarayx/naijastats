# Contributing to naijastats

Thank you for helping make Nigerian data easier to use. Contributions of
every size are welcome: code, documentation, bug reports, new data sources,
teaching examples, or just telling us what data you need.

## Ways to help

- **Report a problem or request a dataset**: open an issue using one of the templates.
- **Fix something small**: look for issues labelled `good first issue`.
- **Add a data source**: see "Adding a new source" below.
- **Write an example**: a short notebook in `examples/` showing a real analysis.

## Development setup

```bash
git clone https://github.com/datarayx/naijastats
cd naijastats
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -m "not live"      # fast offline tests
pytest -m live            # optional: hits the real APIs
ruff check src tests
```

## Adding a new source

1. Create a module in `src/naijastats/` (e.g. `nbs.py`). Fetch with `naijastats._http.get_json`
   (or add a similar helper for CSV/Excel) so timeouts, retries and errors stay consistent.
2. Return a **tidy** DataFrame: one row per observation, lowercase snake_case column names,
   real `datetime`/numeric dtypes, and a clear unit in the column name or docstring.
   Add the source to `SOURCES` in `sources.py` and put `@with_source("your_function")` on the function,
   which fills in `df.attrs`. Then add the function to `TABLES` in `tests/test_provenance.py`.
3. Write offline tests with a small saved sample of the real response (see `tests/conftest.py`),
   plus one `@pytest.mark.live` smoke test.
4. Export the public function in `__init__.py`, document it in the README table, and add a
   line to `CHANGELOG.md`.

## Pull requests

- Keep each PR focused on one change, and include tests.
- Describe the data source and link to it in the PR description.
- Be kind in reviews. We follow the [Code of Conduct](CODE_OF_CONDUCT.md).

Every merged contributor is credited in the release notes.

## When a data source changes

Every morning a GitHub Action downloads real data from each source and checks known figures. If a
publisher changes a file layout, it opens an issue labelled `upstream-change` (one at a time) and
closes it once the check passes again. Those issues are a good place to start contributing.
