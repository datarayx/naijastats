# Contributing

naijastats is built in the open, and newcomers are welcome, including first-time open-source
contributors.

## Ways to help

- **Use it and tell us what's missing.** [Request a dataset](https://github.com/datarayx/naijastats/issues/new?template=data_request.md).
- **Pick a starter task.** Issues labelled
  [good first issue](https://github.com/datarayx/naijastats/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)
  are small and well described.
- **Add a data source.** The NBS parsers for [inflation](https://github.com/datarayx/naijastats/issues/1)
  and [food prices](https://github.com/datarayx/naijastats/issues/2) are the most-wanted features.
- **Add a gallery example.** Show a real analysis in a short script or notebook.

## Set up

```bash
git clone https://github.com/datarayx/naijastats
cd naijastats
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -m "not live"      # fast offline tests
ruff check src tests
```

To preview this website locally: `pip install mkdocs-material` then `mkdocs serve`.

## The rules for data

1. **Every dataset needs a source.** Add it to `SOURCES` in `src/naijastats/sources.py`: publisher, URL,
   licence, status.
2. **Never guess or fill in values.** If something can't be verified, leave it out and say so.
3. **Return tidy data:** one row per observation, snake_case columns, real dates and numbers, units clear.
4. **Test with a saved sample** of the real response, plus one live test.

The full guide is in
[CONTRIBUTING.md](https://github.com/datarayx/naijastats/blob/main/CONTRIBUTING.md). Every merged
contributor is credited in the release notes.

## When a data source changes

Every morning a GitHub Action downloads real data from each source and checks known figures. If a
publisher changes a file layout, it opens an issue labelled `upstream-change` (one at a time) and
closes it once the check passes again. Those issues are a good place to start contributing.
