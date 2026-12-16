# Architecture

The Schaumburg Visualizer turns a YAML file into a graph of small processing units called **nodes**, connects them through named **topics**, and pushes recorded sensor data through the graph into Rerun and a PDF report. This document explains how those pieces fit together and why they're built the way they are. For the config format see [config.md](config.md); for individual nodes see the [node catalog](nodes/README.md).

## What happens during a run

`python -m src.schaumburg_visualizer.main config.yaml` goes through these steps, all in `main.py`:

1. **Start Rerun.** `rr.init("demo", spawn=True)` creates the global recording and spawns the viewer, then `rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)` declares the world frame as right-handed, Z-up.
2. **Create the broker.** One `Broker` instance is created and passed to every node.
3. **Build the pipeline.** `builder.load_pipeline()` reads the YAML and constructs every node. Each node declares its publishers and subscriptions in its constructor, so by the time this returns, the whole graph is wired. It also returns the Rerun blueprint built from `visuals.layout`.
4. **Validate.** `broker.validate()` lists topics with subscribers but no publisher, or publishers but no subscriber, and each one is printed as a `WARNING`. With `-g`, the graph is also drawn to `pipeline_graph.svg`.
5. **Send the layout.** `rr.send_blueprint()` arranges the viewer before any data arrives.
6. **Stream.** Every node that implements the `DataSource` protocol (has an `async start()`) is started with `asyncio.gather`. Sources publish one message at a time, and each message flows through the graph synchronously.
7. **Report.** When every source has returned, an `FpdfBuilder` document is created, `render_section(doc)` is called on every node that implements the `Report` protocol (in config order), and the result is saved as `report.pdf`.

```mermaid
sequenceDiagram
    participant M as main.py
    participant B as builder
    participant K as Broker
    participant S as Sources
    participant N as Other nodes
    M->>M: rr.init, log Z-up world frame
    M->>B: load_pipeline(config, broker)
    B->>K: nodes declare publishers and subscriptions
    B-->>M: nodes, blueprint
    M->>K: validate(), print warnings
    M->>M: send blueprint (and draw graph with -g)
    M->>S: asyncio.gather(start())
    loop every row of every source
        S->>K: publish(message)
        K->>N: callbacks, synchronously, depth first
    end
    M->>N: render_section(doc) on each report
    M->>M: save report.pdf
```

## Module map

| Path (under `src/schaumburg_visualizer/`) | Responsibility |
|---|---|
| `main.py` | CLI. Creates the Rerun recording and the broker, builds, validates, runs the sources, writes the report. |
| `builder.py` | `load_pipeline()`: YAML to nodes plus a blueprint. Defines `ConfigError`. |
| `core/broker.py` | `Broker`: routes messages by topic, `validate()`, `build_dependancy_graph()`. |
| `core/publisher.py`, `core/subscriber.py` | `Publisher` and `Subscription`, the edges between nodes and topics. |
| `core/node.py` | `Node`, the base class of every node. |
| `core/registry.py` | The `register_node` decorator, the five registries, `get_registry()`. |
| `messages/` | Message dataclasses (`RawEntry`, `Position`, `Orientation`, `Point`) and the `Series` protocol. |
| `timeparsers/` | Timestamp parsers and `create_timestamp_parser()`, used by sources. |
| `builtin/__init__.py` | Imports every module under `builtin/` so their nodes register themselves. |
| `builtin/sources/` | The `DataSource` protocol and the `csv` source. |
| `builtin/data_loaders/` | `position` and `orientation` loaders. |
| `builtin/processing/` | Frame transforms and `approx_time_sync`. |
| `builtin/sinks/` | Visual nodes (`cube`, `time_series`, `spatial_view`) and the legacy `View` protocol. |
| `builtin/reports/` | The `Report` and `ReportBuilder` protocols, `rmse` and `lag_estimation`. |
| `utils/rerun_layout_manager.py` | `Blueprint_Factory`: the `layout` section to a Rerun blueprint. |
| `utils/fpdf_wrapper.py` | `FpdfBuilder`, the PDF implementation of `ReportBuilder`. |
| `graph_render.py` | `render_dependency_graph()`, used by `-g`. |
| `pdf_test.py` | A scratch script, not used by the pipeline (nor is `scratch.py` in the repository root). |

## Messaging: broker, publishers, subscriptions

Nodes never call each other. A node publishes a message to a topic, and the broker hands it to every subscription on that topic. This idea comes straight from ROS, and it buys two things:

- **Decoupling.** A publisher doesn't know who listens or what they do with the data, and the broker doesn't know or care what the messages are. Only the nodes at each end of a topic agree on the message type.
- **Fan-out and fan-in.** A topic can have any number of publishers and subscribers. The same orientation stream can feed a 3D view, a plot and a report without any extra plumbing.

```mermaid
flowchart LR
  subgraph A["Node A"]
    P["Publisher<br/>topic /imu/orientation"]
  end
  subgraph B["Node B"]
    S1["Subscription<br/>callback handle_message"]
  end
  subgraph C["Node C"]
    S2["Subscription<br/>callback handle_message"]
  end
  P -- "publish(msg)" --> K(("Broker"))
  K -- "_receive(msg)" --> S1
  K -- "_receive(msg)" --> S2
```

The three classes in `core/` are small:

- **`Broker`** keeps two maps, topic to list of `Subscription` and topic to list of `Publisher`. `publish(topic, message)` calls `_receive(message)` on every subscription for that topic, in the order they were registered. The docstring calls it a singleton, but nothing enforces that: `main.py` creates one and passes it to every node.
- **`Publisher`** registers itself with the broker when it's created and forwards `publish(message)` to `broker.publish(topic, message)`.
- **`Subscription`** registers itself with the broker when it's created and holds a list of callbacks, each of which is called with every message.

Nodes create these through `Node.declare_publisher()` and `Node.declare_subscription()`, never directly. Because publishers and subscriptions register at creation, the broker knows the complete graph as soon as the nodes are built, which is what makes `validate()` and the `-g` graph possible before any data flows.

## Nodes

`Node` (`core/node.py`) is the base class of everything in the pipeline. It holds the node's `entity_path` (the `name` from the config), the shared `broker`, and the node's declared subscriptions and publications. Subclasses must implement `handle_message(message)`, which is the default callback for subscriptions declared without one.

Every node is constructed the same way, `cls(name, broker, config_dict)`, and is expected to do all its wiring in the constructor. The five node categories match the five config sections:

| Category | Config section | Subscribes | Publishes | Extra contract |
|---|---|---|---|---|
| source | `sources` | nothing | `RawEntry` | `async def start()` (`DataSource` protocol) |
| loader | `loaders` | `RawEntry` | typed message | none |
| filter | `filters` | typed messages | typed messages | none |
| visual | `visuals.nodes` | typed messages | nothing (logs to Rerun) | none |
| report | `reports` | typed messages | optional | `render_section(doc)` (`Report` protocol) |

The extra contracts are `typing.Protocol` classes marked `@runtime_checkable`. `main.py` uses `isinstance(node, DataSource)` and `isinstance(node, Report)` to find sources and reports among the built nodes. Sources are a slightly awkward fit for `Node`: they never subscribe, but must still define `handle_message`, which raises `NotImplementedError`.

How to write new nodes is covered in [building-nodes.md](building-nodes.md).

## Execution model

There are no threads and no queues between nodes. Concurrency exists only between sources: each source is an asyncio coroutine that publishes one message and then yields with `await asyncio.sleep(0)`.

A publish is an ordinary chain of function calls: `Publisher.publish` → `Broker.publish` → `Subscription._receive` → each callback, which may publish in turn. That has some consequences worth knowing:

- **A message is fully processed before the source moves on.** Everything downstream of it, including Rerun logging, runs inside the source's `publish()` call. A slow node slows the whole pipeline.
- **Delivery order is construction order.** Subscribers to one topic are called in the order they subscribed, which is the order their nodes were built.
- **Streams arrive interleaved, not in timestamp order.** Sources take turns one message at a time, so files with different rates drift apart in arrival order. With the bundled logs (120 Hz and about 117.6 Hz), the IMU's timestamps are about 2.4 s ahead of OptiTrack's by the time the IMU file ends. Nodes must not assume messages from different topics arrive in time order; `approx_time_sync` buffers to cope with this.
- **Replay isn't real time.** Files are pushed through as fast as the nodes can process them. Rerun's `time` timeline is what lets you replay at sensor speed afterwards.
- **An exception anywhere stops the run.** An error raised in any callback unwinds to the source's `start()`, out of `asyncio.gather`, and ends the program before the report is written.

The only buffering in the system is whatever nodes keep themselves, such as the per-topic queues in `approx_time_sync` or the samples a report collects.

## Messages and time

Messages are frozen dataclasses in `messages/`. Because they're immutable and shared by every subscriber of a topic, nodes create new messages rather than modifying the ones they receive.

| Type | Fields | Produced by |
|---|---|---|
| `RawEntry` | `source`, `timestamp_ns`, `fields: dict[str, Any]` (a whole CSV row, values as strings) | sources |
| `Position` | `x`, `y`, `z`, `timestamp_ns` | `position` loader, `position_frame_transform` |
| `Orientation` | `x`, `y`, `z`, `w`, `timestamp_ns` (scalar-last quaternion, as in SciPy and Rerun) | `orientation` loader, `orientation_frame_transform` |
| `Point` | `data`, `data_name`, `timestamp_ns` | `lag_estimation` |
| `tuple` | one message per input topic, in `input_topics` order | `approx_time_sync` |

`Position`, `Orientation` and `Point` also implement the `Series` protocol (`serialize()` returning a dict of named floats, and `get_time_ns()`), which is what `time_series` plots.

All timestamps are integer nanoseconds since the Unix epoch. Sources convert whatever their input uses with a `TimeParser`, and visuals hand the value to Rerun as `np.datetime64(timestamp_ns, "ns")` on a timeline named `time`, so the viewer shows absolute dates and times.

## Registry and discovery

Node classes register themselves with a decorator:

```python
@register_node("filter", "approx_time_sync")
class AproxTimeSync(Node): ...
```

`core/registry.py` holds five dictionaries, one per category, mapping the `type` key used in YAML to the class. `get_registry("filters")` strips the trailing `s` from the section name to find the right one.

Registration happens on import, so something has to import the modules. `builder.py` imports `builtin`, and `builtin/__init__.py` walks every subpackage with `pkgutil.walk_packages` and imports every module it finds. That means:

- A new node module under `builtin/` is picked up without being added to any list.
- Folder names are only a convention (`data_loaders/` holds loaders, `processing/` holds filters, `sinks/` holds visuals). The decorator's category is what decides where a node goes.
- A new subfolder must contain an `__init__.py`, or it's skipped.
- Modules outside `builtin/` are never discovered.
- An import error in any module under `builtin/` stops startup.

## The config builder

`load_pipeline(config_path, broker)` in `builder.py`:

1. Loads the YAML and rejects unknown top-level sections.
2. Goes through the sections in a fixed order (`sources`, `loaders`, `filters`, `visuals`, `reports`), skipping missing or empty ones. For `visuals`, it first builds the blueprint from `layout` with `Blueprint_Factory`, then takes the entries from `nodes`.
3. For each entry, checks for `type` and `name`, looks the type up in the section's registry, recursively builds any `children` listed in the entry's `config` first, then calls `cls(name, broker, config)`.
4. Returns the list of built nodes and the blueprint.

Errors are raised as `ConfigError` with a location of the form `config.yaml:filters[3]`, including exceptions thrown by node constructors, so nodes should validate their config in the constructor. The full list of messages is in [config.md](config.md#errors-and-what-they-mean).

Because wiring is done by topic name and no data flows until every node exists, the order of sections and entries in the file doesn't affect how nodes are connected.

## Rendering with Rerun

Visual nodes call the `rerun` module directly, using the global recording created by `rr.init` in `main.py`. A visual's `name` is its Rerun entity path. Static parts (such as a cube's box) are logged once in the constructor, and every message sets the `time` timeline before logging.

The window layout comes from the `visuals.layout` section. `Blueprint_Factory` turns it into a `rerun.blueprint.Blueprint` of containers and views, and links views to visual nodes by entity path: each view's origin is the common parent of the paths it lists. See [config.md](config.md#layout) for the rules.

Before the `layout` section existed, each visual built its own view through a `blueprint()` method (the `View` protocol in `builtin/sinks/base.py`), and `main.py` put them all in a grid. That code is now commented out, and `spatial_view` and `time_series` still carry the unused method.

## Reports

Report nodes collect data while the run is going and write it out at the end. The `Report` protocol (`builtin/reports/base.py`) requires one method, `render_section(doc)`, where `doc` is a `ReportBuilder` with `heading`, `paragraph`, `figure`, `table`, `page_break` and `save` methods.

`main.py` uses `FpdfBuilder` (`utils/fpdf_wrapper.py`), which adds a running header (report title, subtitle and a timestamp), page-numbered footers, optional table of contents, and page-break handling around headings, figures and tables. The title "HSB Humanoid Validation Report" and the output path `report.pdf` are hard-coded in `main.py`. The builder API is described in [nodes/reports.md](nodes/reports.md#the-report-builder).

## Diagnostics

- **Broker warnings.** After building, every topic with subscribers but no publisher, or publishers but no subscriber, is printed as a `WARNING`. These are only warnings; the run continues.
- **Dependency graph (`-g`).** `broker.build_dependancy_graph()` produces a map from each publishing node's name to the names of the nodes subscribed to its topics. `graph_render.py` lays it out left to right by topological generation (falling back to a spring layout if the graph has a cycle) and saves `pipeline_graph.svg`. Boxes are node names, not topics, so an `approx_time_sync` appears under its `name`, not its `output_topic`.
- **Sync statistics.** `approx_time_sync` counts emitted, dropped and overflowed messages (`stats()`), but nothing prints them yet.

## Design notes

These are the main decisions visible in the code and commit history, and where the author has said things are heading.

- **Pub/sub so that frames can be fixed before syncing.** The original design synced data before transforming it. The switch to a ROS-like graph (commit `f827876`) was made so that each stream can be moved into a common frame first, and synced afterwards with an approach modelled on ROS 2 message filters.
- **Types live in the nodes, not the messaging.** The broker routes anything, and each node assumes the type it needs. That keeps the core tiny and makes new message types free to add, at the cost of type errors appearing only when the first message arrives. The author has noted wanting a more explicit way to declare the types flowing between nodes (commit `5c793ce`).
- **Roles through protocols.** Sources, reports and (formerly) views are identified with runtime-checkable protocols. The same commit notes a plan to move to subclasses of `Node`, which would give better type checking and make the contracts more prescriptive.
- **Rerun is called directly from nodes.** Wrapping Rerun so nodes don't call its API (and so it could be swapped or isolated) is on the [ongoing work](ON-GOING-WORK.md) list, along with a socket source for live data.

## Known limitations

Each of these was confirmed against the code at commit `83074d2`.

- **Python 3.14 is required**, because signatures refer to names imported only under `TYPE_CHECKING`, which works only with 3.14's deferred annotations.
- **The program must be run from the repository root with `python -m`**, because of the absolute `src.` imports, and relative paths in configs are resolved from the current directory.
- **`visuals` must be a mapping with a `layout`.** Configs that list visuals directly (the older format) fail with an `AttributeError`, and a config without a layout fails at startup.
- **Layout support is partial.** Only `spatial3d` and `timeseries` views are implemented, although the error message also lists five other types. Only the first item of `layout` is used, it must be a container, and a view's `name` is ignored in favour of its origin path. The factory also prints debug output while building.
- **The last set of each `approx_time_sync` is never emitted**, because `main.py` doesn't call `close()` at the end of the stream.
- **`position_frame_transform` only supports `side: left`.** Any other value raises `UnboundLocalError` on the first message.
- **The report title, output path and Rerun app id are hard-coded** in `main.py`.
- **Dependencies are unpinned**, and Rerun's API changes between releases. Last tested with rerun-sdk 0.46.1.
