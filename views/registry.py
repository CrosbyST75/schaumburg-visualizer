from typing import Any
from .base import View

# List of input variables
VIEW_REGISTRY: dict[str, tuple[type[View], list[Any]]] = {}

def visual(name: str, inputs: list[type[Any]]):
    def decorator(cls: type[View]) -> type[View]:
        if name in VIEW_REGISTRY:
            raise ValueError(f"View already registered: {name!r}")

        VIEW_REGISTRY[name] = (cls, inputs)
        return cls

    return decorator
