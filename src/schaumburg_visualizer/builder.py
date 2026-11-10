from src.schaumburg_visualizer.utils.rerun_layout_manager import Blueprint_Factory
from typing import List
from pathlib import Path
import rerun.blueprint as rrb 
import yaml

from . import builtin  # Causes the packages inside to be registered
from .core import Broker, Node
from .core.registry import get_registry

SECTIONS = ["sources", "loaders", "filters", "visuals", "reports"]


class ConfigError(Exception):
    """Error raised specifically when parsing the yaml to construct a visualization."""


def load_pipeline(config_path: str | Path, broker: Broker) -> tuple[list[Node], rrb.Blueprint | None]:
    config_path = Path(config_path)
    layout = None
    with open(config_path, "r") as f:
        config = yaml.safe_load(f) or {}

    unknown_sections = set(config) - set(SECTIONS)

    if unknown_sections:
        raise ConfigError(
            f"{config_path}: unknown top-level section(s) {sorted(unknown_sections)}. "
            f"Valid sections: {SECTIONS}"
        )

    built: list[Node] = []
    for section in SECTIONS:
        registry = get_registry(section)
        if config.get(section, []) is None:
            continue

        section_items = config.get(section, [])
        if section == "visuals":
            layout = Blueprint_Factory().from_cfg(cfg=config.get(section, {}))
            section_items = section_items.get("nodes", [])
        for i, entry in enumerate(section_items):
            built.extend(_build_node(config_path, section, i, entry, registry, broker))
    return built, layout


def _build_node(config_path, section, index, entry, registry, broker) -> List[Node]:
    location = f"{config_path}:{section}[{index}]"
    if "type" not in entry:
        raise ConfigError(f"{location}: missing required 'type' field")
    if "name" not in entry:
        raise ConfigError(f"{location}: missing required 'name' field")

    nodes : List[Node] = []
    entry_type = entry["type"]
    cls = registry.get(entry_type)
    if cls is None:
        available = (
            ", ".join(sorted(registry))
            or "(none registered! check that builtin/ discovery ran.)"
        )
        raise ConfigError(
            f"{location}: unknown {section[:-1]} type {entry_type!r}. Available: {available}"
        )

    raw_config = entry.get("config", {})
    # Check for children if so iterate through them and add to built_list
    children = raw_config.get("children", [])
    for i, child in enumerate(children):
        nodes.extend(_build_node(config_path, section, i, child, registry, broker))
    try:
        nodes.append(cls(entry["name"], broker, raw_config))
        return nodes
    except Exception as e:
        raise ConfigError(
            f"{location}: failed to construct {entry_type!r} ({cls.__qualname__}) "
            f"from config {raw_config}: {e}"
        ) from e
