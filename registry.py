from loaders.base import Loader
from enum import Enum, auto
from functools import wraps
from typing import Any, Callable

LOADERS: dict[str, tuple[type[Loader], Any]] = {}

def loader(name: str, output: Any):
    def decorator(cls: type[Loader]) -> type[Loader]:
        if name in LOADERS:
            raise ValueError(f"Loader already registered: {name!r}")

        LOADERS[name] = (cls, output)
        return cls

    return decorator


def create_loader(
    name: str,
    stream_name: str,
    fields: list[str],
    ) -> tuple[Loader, Any]:
    try:
        cls, output = LOADERS[name]
    except KeyError:
        raise ValueError(f"Unknown loader: {name!r}") from None

    return cls(stream_name, fields), output
