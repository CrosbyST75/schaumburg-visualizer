from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator


@dataclass
class NodeContext:
    """Runtime information available to a node"""
    timestamp: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
