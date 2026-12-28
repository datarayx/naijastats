"""Old names that still work, with a warning, until naijastats 2.0."""

from __future__ import annotations

import functools
import inspect
import warnings


def warn_renamed(old: str, new: str, stacklevel: int = 3) -> None:
    """Tell the caller's own code which name to use. FutureWarning is shown by default."""
    warnings.warn(
        f"{old} is now {new}. The old name will stop working in naijastats 2.0.",
        FutureWarning,
        stacklevel=stacklevel,
    )


def renamed_options(renamed: dict[str, str] | None = None, values: dict[str, dict] | None = None):
    """Accept a function's old option names and old option values.

    ``renamed`` maps an old option name to its new one. ``values`` maps an option (by its new
    name) to ``{old value: new value}``. Both warn; positional arguments work too.
    """
    renamed, values = renamed or {}, values or {}

    def decorate(func):
        sig = inspect.signature(func)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for old, new in renamed.items():
                if old not in kwargs:
                    continue
                if new in kwargs or new in sig.bind_partial(*args).arguments:
                    raise TypeError(f"{func.__name__}() got both {new}= and its old name {old}=")
                warn_renamed(f"{func.__name__}({old}=)", f"{new}=")
                kwargs[new] = kwargs.pop(old)
            try:
                bound = sig.bind(*args, **kwargs)
            except TypeError as exc:
                raise TypeError(f"{func.__name__}() {exc}") from None
            for option, changes in values.items():
                given = bound.arguments.get(option, inspect.Parameter.empty)
                if (given is None or isinstance(given, str)) and given in changes:
                    new = changes[given]
                    warn_renamed(f"{func.__name__}({option}={given!r})", f"{option}={new!r}")
                    bound.arguments[option] = new
            return func(*bound.args, **bound.kwargs)

        return wrapper

    return decorate
