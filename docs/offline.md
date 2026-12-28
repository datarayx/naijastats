# Working offline and caching

By default naijastats downloads fresh data on every call, so you always get what the publisher
shows today. For a classroom, a workshop with poor internet, or an analysis you rerun many times,
switch on the **local cache**:

```python
import naijastats as ns

ns.set_cache_dir()  # saves downloads in ~/.naijastats
ns.inflation()  # downloads from NBS and keeps a copy
ns.inflation()  # instant: read from your disk
```

## How it works

- Every download (CBN, NBS, World Bank) is saved in the cache folder and reused until it is
  **24 hours** old; after that, naijastats fetches a fresh copy.
- If a source **cannot be reached**, naijastats uses the last copy it saved and tells you with a
  `StaleCacheWarning`, including when that copy was downloaded. Your notebook keeps working.
- Only responses that read correctly are saved, so a maintenance page never replaces good data. If
  a source sends one, naijastats uses your saved copy and warns you.

## Options

```python
ns.set_cache_dir("data/cache")  # any folder, e.g. inside your project
ns.set_cache_dir(max_age_hours=7 * 24)  # refresh weekly
ns.set_cache_dir(max_age_hours=float("inf"))  # never refresh: fully offline after the first run
ns.set_cache_dir(max_age_hours=0)  # always try the source, keep a copy as a fallback
ns.set_cache_dir(None)  # switch the cache off again

ns.cache_info()  # what is cached: url, fetched, size_mb, age_hours
ns.clear_cache()  # delete all cached downloads
```

To switch it on without changing code (for example for a whole class), set an environment
variable before starting Python:

```bash
export NAIJASTATS_CACHE_DIR=~/.naijastats
export NAIJASTATS_CACHE_MAX_AGE_HOURS=168  # optional
```

## Preparing a class

Run the notebook once with internet and `ns.set_cache_dir("cache", max_age_hours=float("inf"))`,
then copy the `cache` folder to the students' machines (or a shared drive). Everyone gets the same
figures, with or without internet.

!!! note
    Cached data is what the publisher showed **when it was downloaded**. CBN and NBS sometimes
    revise figures; clear the cache or lower `max_age_hours` when you need the latest values.

## When the NBS website is down

The NBS website is sometimes slow or offline for a day or two. To keep your code working,
naijastats keeps a **backup of the NBS tables** it reads (national and state inflation, food
prices, and GDP on the 2019 base), refreshed every night from NBS by an automated job on GitHub.

If NBS cannot be reached, or its files cannot be read, and you have no cached copy, `ns.inflation()`, `ns.state_inflation()`,
`ns.food_prices()` and `ns.gdp()` load the backup instead and warn you:

```text
MirrorDataWarning: NBS could not be reached, so naijastats used its backup of
the NBS figures, taken 2026-12-21 20:01 UTC (latest period: 2026-11). The numbers are as NBS
published them; anything released since is missing.
```

If NBS answers but its page or file is not what naijastats expected, the warning says that instead.
Either the site is under maintenance or NBS has changed its layout. If it continues, update naijastats.

- The figures are exactly those NBS published: the backup stores naijastats' own parsed tables,
  nothing is estimated or filled in.
- The order is: NBS → your disk cache (if switched on) → the backup → an error.
- A month the backup doesn't hold still raises the original error rather than returning nothing.
- To turn it off, set the environment variable `NAIJASTATS_MIRROR=0`; then an NBS outage raises
  an error, as before. To treat the warning as an error in a pipeline:
  `warnings.simplefilter("error", ns.MirrorDataWarning)`.

The backup lives on the [`data-mirror` branch](https://github.com/datarayx/naijastats/tree/data-mirror/nbs)
of the repository, with a `manifest.json` showing when each table was last refreshed.
