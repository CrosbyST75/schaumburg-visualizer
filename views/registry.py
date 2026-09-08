from typing import Any

# List of input variables
_VISUAL_REGISTRY: dict[str, tuple[type, dict[str, type]]] = {}

def visual(name: str, schema: dict[str, type]):
    def wrap(cls):
        _VISUAL_REGISTRY[name] = (cls, schema)
        return cls
    return wrap
