# Building a node

Nodes are the units of work in the pipeline. Adding one means writing a class, registering it under a `type` key, and using that key in a config; the builder, broker and graph tooling pick it up automatically. This guide covers the contract every node follows, the extra rules for each category, and how to test a node on its own. [ARCHITECTURE.md](ARCHITECTURE.md) explains the machinery underneath.

Every code sample on this page has been run against the current codebase.

## Checklist

1. Pick the category: `source`, `loader`, `filter`, `visual` or `report` (the config section it will live in, singular).
2. Add a module under `src/schaumburg_visualizer/builtin/`. Any subfolder works, but a new subfolder needs an `__init__.py`.
3. Write a small config class that reads and checks the keys from the config dict.
4. Subclass `Node`, and declare publishers and subscriptions in `__init__`.
5. Implement `handle_message`, or give each subscription its own callback.
6. Register the class with `@register_node("<category>", "<type key>")`.
7. Use it in a config and run with `-g`. Fix any broker warnings.
8. Document it on the matching page under [`docs/nodes/`](nodes/README.md).

## Worked example: a `time_offset` filter

The [current experiment](experiments/imu-vs-optitrack-2026-08-05.md) measures a lag between two sensors, but there's no node that can shift a stream's timestamps to correct for it. Here's one, saved as `src/schaumburg_visualizer/builtin/processing/time_offset.py`:

```python
from dataclasses import replace
from typing import Any, override

from ...core import Broker, Node
from ...core.registry import register_node


class TimeOffsetConfig:
    def __init__(self, cfg: dict):
        self.input_topic: str = cfg["input_topic"]
        self.offset_ns: int = int(cfg.get("offset_ns", 0))


@register_node("filter", "time_offset")
class TimeOffset(Node):
    """Shifts the timestamp of every message on `input_topic` by `offset_ns`."""

    def __init__(self, entity_path: str, broker: Broker, cfg: dict):
        super().__init__(entity_path, broker)
        self.cfg = TimeOffsetConfig(cfg)
        self.pub = self.declare_publisher(self.entity_path)
        self.sub = self.declare_subscription(self.cfg.input_topic)

    @override
    def handle_message(self, message: Any) -> None:
        shifted = replace(message, timestamp_ns=message.timestamp_ns + self.cfg.offset_ns)
        self.pub.publish(shifted)
```

It works for any message with a `timestamp_ns` field (`Position`, `Orientation`, `Point`, `RawEntry`). Use it like any built-in node:

```yaml
filters:
  - type: time_offset
    name: /imu/orientation_shifted
    config:
      input_topic: /imu/orientation
      offset_ns: 15000000   # +15 ms
```

That's the whole integration: there are no imports to add and no lists to update. Here's what each piece does.

- **`@register_node("filter", "time_offset")`** adds the class to the filter registry under the key used in YAML. The registry is filled when `builder.py` imports `builtin`, whose `__init__.py` imports every module under `builtin/` (see [registry and discovery](ARCHITECTURE.md#registry-and-discovery)).
- **The constructor signature.** The builder creates every node as `cls(name, broker, config)`: the entry's `name`, the shared `Broker`, and the entry's `config` mapping (an empty dict if the entry has none). Keep this signature.
- **`super().__init__(entity_path, broker)`** stores the `name` as `self.entity_path`, and the broker as `self.broker`.
- **The config class** reads keys out of the dict: required keys with `cfg["key"]`, optional ones with `cfg.get("key", default)`. Any exception raised here is reported as a `ConfigError` that names the config file, section and entry, so validate early (shapes, allowed values) rather than failing when the first message arrives.
- **`declare_publisher(self.entity_path)`** creates the output. Publishing on your own `name` keeps the "name is the output topic" convention every config relies on.
- **`declare_subscription(topic)`** subscribes to a topic. Without a callback argument, messages go to `handle_message`.
- **`handle_message`** receives each message and publishes the result. Messages are frozen dataclasses shared with every other subscriber, so create a new one (`dataclasses.replace` is handy) instead of modifying the one you got, and carry `timestamp_ns` through.

Declare every publisher and subscription in `__init__`. The broker checks the wiring, and `-g` draws the graph, after the nodes are built but before any data flows, so anything declared later is invisible to both.

## The `Node` API

`Node` is defined in `src/schaumburg_visualizer/core/node.py`.

| Member | Purpose |
|---|---|
| `entity_path: str` | The entry's `name`. |
| `broker: Broker` | The shared broker. |
| `declare_publisher(topic) -> Publisher` | Creates the publisher for `topic`, or returns the existing one. Call `.publish(message)` on it. |
| `declare_subscription(topic, callback=None) -> Subscription` | Subscribes to `topic`. `callback(message)` defaults to `handle_message`. |
| `handle_message(message)` | Abstract. Every node must define it, even if it's never called. |
| `subscriptions`, `publications` | What the node has declared. |

Some rules of thumb:

- **Keep `handle_message` fast.** It runs inline: the source that published the message waits until every node downstream has handled it. Heavy work belongs at the end of the run (as in reports) or on a coarser schedule (as `lag_estimation` does every `hop_s`).
- **Exceptions stop the run.** An error raised while handling a message propagates up to the source and ends the program, without writing the report.
- **Message types aren't declared.** Nothing checks at startup that a node's input matches what the node upstream produces. Document what you consume and produce, and fail with a clear message if you get something unexpected.
- **There's no end-of-stream signal.** Nodes aren't told when the sources have finished. (`approx_time_sync` has a `close()` method for this, but `main.py` never calls it.) Reports get a final call to `render_section`; other nodes get nothing.

## Config classes

Every built-in node keeps its config parsing in a small class next to the node, and yours should too:

```python
class TimeOffsetConfig:
    def __init__(self, cfg: dict):
        self.input_topic: str = cfg["input_topic"]          # required
        self.offset_ns: int = int(cfg.get("offset_ns", 0))  # optional, with a default
```

Keys the class doesn't read are ignored, so a misspelled optional key silently falls back to its default. To catch that, reject keys you don't know:

```python
        allowed = {"input_topic", "offset_ns", "children"}
        if unknown := set(cfg) - allowed:
            raise ValueError(f"unknown config key(s) {sorted(unknown)}; expected {sorted(allowed)}")
```

`children` is the builder's [nested-entry key](config.md#nested-children). It's passed through in the parent's config, so allow it.

## Category rules

### Sources

- Implement `async def start(self)`, the `DataSource` protocol in `builtin/sources/base.py`. `main.py` finds sources by checking for it.
- Publish `RawEntry(source=self.entity_path, timestamp_ns=..., fields={...})` on your `name`. Timestamps must be integer nanoseconds since the Unix epoch; if your input needs a `time` setting like `csv`'s, reuse `create_timestamp_parser()`.
- Yield after every message with `await asyncio.sleep(0)`, or await real I/O, so the other sources get to run.
- Return when the data ends. The run finishes when every source's `start()` has returned.
- Sources don't subscribe to anything, so make `handle_message` raise `NotImplementedError`.

A synthetic source, handy for testing other nodes:

```python
import asyncio
from typing import Any

from ...core import Broker, Node
from ...core.registry import register_node
from ...messages.raw import RawEntry
from ..sources.base import DataSource


@register_node("source", "counter")
class CounterSource(Node, DataSource):
    """Publishes `count` rows of synthetic data, `period_ns` apart."""

    def __init__(self, entity_path: str, broker: Broker, cfg: dict):
        super().__init__(entity_path, broker)
        self.count: int = cfg.get("count", 100)
        self.start_ns: int = cfg.get("start_ns", 0)
        self.period_ns: int = cfg.get("period_ns", 10_000_000)
        self.pub = self.declare_publisher(self.entity_path)

    async def start(self):
        for i in range(self.count):
            stamp = self.start_ns + i * self.period_ns
            self.pub.publish(RawEntry(self.entity_path, stamp, {"value": str(i)}))
            await asyncio.sleep(0)  # let the other sources run

    def handle_message(self, message: Any):
        raise NotImplementedError("Source nodes do not subscribe to anything")
```

### Loaders

- Subscribe to one `input_topic` of `RawEntry` messages, and publish one typed message per row on your `name`.
- The values in `fields` are strings, so convert them.
- Copy `timestamp_ns` from the `RawEntry`.

A loader that turns any column into a `Point`, which `time_series` can plot:

```python
from typing import override

from ...core import Broker, Node
from ...core.registry import register_node
from ...messages.raw import RawEntry
from ...messages.spatial import Point


@register_node("loader", "scalar")
class ScalarLoader(Node):
    """Turns one CSV column into a stream of Point messages."""

    def __init__(self, entity_path: str, broker: Broker, cfg: dict):
        super().__init__(entity_path, broker)
        self.column: str = cfg["column"]
        self.pub = self.declare_publisher(self.entity_path)
        self.declare_subscription(cfg["input_topic"])

    @override
    def handle_message(self, message: RawEntry) -> None:
        value = float(message.fields[self.column])
        self.pub.publish(Point(value, self.column, message.timestamp_ns))
```

### Filters

A single-input filter looks like `time_offset` above. For several inputs, give each subscription its own callback, and bind the topic's index with a default argument, as `approx_time_sync` does. (A plain closure would see only the last value of `index`.)

```python
        self.subs = [
            self.declare_subscription(topic, lambda msg, index=index: self.sample_callback(index, msg))
            for index, topic in enumerate(self.cfg.input_topics)
        ]

    def handle_message(self, message): ...   # still required by Node, never called
```

If a filter publishes somewhere other than its `name`, call the key `output_topic`, as `approx_time_sync` does, and say so in its docs.

### Visuals

- Log with `rerun` directly, under `self.entity_path`.
- Log anything that never changes once, in `__init__`, with `static=True`, as `cube` does for its box.
- Before each time-varying log call, set the shared timeline:

  ```python
  rr.set_time("time", timestamp=np.datetime64(message.timestamp_ns, "ns"))
  ```

- Visuals don't publish.
- An entity is only visible if a view in the config's `layout` covers its path. If you need a view type the layout factory doesn't build yet (only `spatial3d` and `timeseries` are implemented), add a case to `Blueprint_Factory._build_view` in `utils/rerun_layout_manager.py`.

Visual nodes log through the global recording that `main.py` creates with `rr.init()` before building the pipeline, so a test that constructs a visual should call `rr.init(...)` first.

### Reports

- Subclass both `Node` and `Report` (from `builtin/reports/base.py`) and implement `render_section(self, doc)`. `main.py` finds reports by checking for that method. Because `Report` is a protocol that defines `render_section` as a do-nothing default, forgetting to implement it isn't an error: your section just never appears.
- Collect data in `handle_message`, and do the heavy work in `render_section`, which runs once, after every source has finished.
- Handle the no-data case by writing a short paragraph and returning. An exception in `render_section` loses the whole PDF.
- Write with the `doc` methods described in [the report builder](nodes/reports.md#the-report-builder), and don't call `doc.save()`.

A small but complete report:

```python
from typing import Any, override

from ...core import Broker, Node
from ...core.registry import register_node
from ..reports.base import Report, ReportBuilder


@register_node("report", "sample_count")
class SampleCount(Node, Report):
    """Counts the messages on `input_topic` and reports the total and the mean rate."""

    def __init__(self, entity_path: str, broker: Broker, cfg: dict):
        super().__init__(entity_path, broker)
        self.input_topic: str = cfg["input_topic"]
        self.declare_subscription(self.input_topic)
        self.stamps: list[int] = []

    @override
    def handle_message(self, message: Any) -> None:
        first = message[0] if isinstance(message, tuple) else message
        self.stamps.append(first.timestamp_ns)

    @override
    def render_section(self, doc: ReportBuilder) -> None:
        doc.heading(f"Sample count: {self.entity_path}")
        duration_s = (max(self.stamps) - min(self.stamps)) / 1e9 if self.stamps else 0.0
        if duration_s <= 0:
            doc.paragraph(f"Not enough data on '{self.input_topic}' ({len(self.stamps)} messages).")
            return
        doc.table(
            [
                ("Messages", len(self.stamps)),
                ("Duration (s)", duration_s),
                ("Mean rate (Hz)", (len(self.stamps) - 1) / duration_s),
            ],
            header=("Metric", "Value"),
            caption=f"Messages on {self.input_topic}",
        )
```

## Messages

Use the existing message types in `messages/` where you can:

| Type | Fields |
|---|---|
| `RawEntry` | `source`, `timestamp_ns`, `fields: dict[str, Any]` |
| `Position` | `x`, `y`, `z`, `timestamp_ns` |
| `Orientation` | `x`, `y`, `z`, `w` (a scalar-last quaternion), `timestamp_ns` |
| `Point` | `data`, `data_name`, `timestamp_ns` |

When you need a new one, add a frozen dataclass to `messages/` with:

- `timestamp_ns: int`, in nanoseconds since the Unix epoch, so `approx_time_sync` can sync it;
- `serialize() -> dict[str, float]` and `get_time_ns() -> int`, the `Series` protocol, so `time_series` can plot it.

`approx_time_sync` emits plain tuples. If your node consumes one, document the order it expects and unpack it by position, as `cube` does with `(Position, Orientation)`.

## Testing a node

Nodes only need a `Broker`, so you can test one without Rerun or a config file: build the node, attach a subscription to its output topic, publish to its input topic, and check what comes out.

```python
from src.schaumburg_visualizer.builtin.processing.time_offset import TimeOffset
from src.schaumburg_visualizer.core import Broker, Subscription
from src.schaumburg_visualizer.messages.spatial import Orientation


class Probe:
    """Stand-in owner for a test subscription (only `entity_path` is used)."""
    entity_path = "/test/probe"


def test_shifts_timestamp():
    broker = Broker()
    TimeOffset("/out", broker, {"input_topic": "/in", "offset_ns": 5})

    received = []
    Subscription(broker, "/out", Probe()).add_callback(received.append)

    broker.publish("/in", Orientation(0.0, 0.0, 0.0, 1.0, timestamp_ns=100))

    assert len(received) == 1
    assert received[0].timestamp_ns == 105
    assert received[0].w == 1.0
```

Save it as `tests/test_time_offset.py` and run `python -m pytest tests` from the repository root, after `pip install pytest`. Use `python -m pytest` rather than plain `pytest`, so that the repository root is on the import path for the `src.` imports.

To try a node inside a whole pipeline without real data, a synthetic source like `counter` above makes a quick input.

## Debugging

- **`ConfigError: <file>:<section>[i]: ...`** comes from the builder: a missing `type` or `name`, an unknown `type` (the message lists the registered ones), or an exception raised in your constructor.
- **A `type` you just added is reported as unknown.** The module isn't under `builtin/`, its folder has no `__init__.py`, or the decorator's category doesn't match the section you used it in.
- **`WARNING: Topic '...' has subscriber(s) [...] but no publisher`** (or the reverse) means a topic name doesn't match. Run with `-g` to see what's connected.
- **An `AttributeError` or `TypeError` on the first message** usually means a node received a message type it didn't expect, such as a single message where it wanted a tuple.
