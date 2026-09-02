from loaders.base import Loader
from enum import Enum, auto
from functools import wraps
from typing import Any, Callable

LOADERS: dict[str, type[Loader]] = {}

def loader(name: str):
    def decorator(cls: type[Loader]) -> type[Loader]:
        if name in LOADERS:
            raise ValueError(f"Loader already registered: {name!r}")

        LOADERS[name] = cls
        return cls

    return decorator


def create_loader(
    name: str,
    stream_name: str,
    fields: list[str],
) -> Loader:
    try:
        cls = LOADERS[name]
    except KeyError:
        raise ValueError(f"Unknown loader: {name!r}") from None

    return cls(stream_name, fields)
