# Configuration reference

A pipeline is a single YAML file. This page covers its structure: the sections, the shape of an entry, how nodes are wired together, the viewer layout, and what the error messages mean. The settings for each node type are in the [node catalog](nodes/README.md), and [`config.yaml`](../config.yaml) in the repository root is a complete working example.

## File structure

```yaml
sources:  [ ...entries... ]       # read data
loaders:  [ ...entries... ]       # parse it into typed messages
filters:  [ ...entries... ]       # transform and time-sync it
visuals:
  nodes:  [ ...entries... ]       # draw it in Rerun
  layout: [ ...one container... ] # arrange the Rerun window
reports:  [ ...entries... ]       # write PDF sections at the end
```

| Section | Shape | Holds | Required |
|---|---|---|---|
| `sources` | list of entries | source nodes | in practice: nothing happens without one |
| `loaders` | list of entries | loader nodes | no |
| `filters` | list of entries | filter nodes | no |
| `visuals` | mapping with `nodes` and `layout` | visual nodes and the window layout | **yes, including `layout`** |
| `reports` | list of entries | report nodes | no |

Any other top-level key is an error. A section can be left out or left empty (`filters:` with nothing under it), with the exception of `visuals`: without a `layout`, the run stops at startup.

Nodes are constructed section by section in the order above, but all wiring is done before any data flows, so the order of sections and entries in the file doesn't matter.

## Entries

Every entry in every section has the same shape:

```yaml
- type: orientation              # which kind of node
  name: /imu/orientation         # this node's name (usually its output topic)
  config:                        # settings for this kind of node
    input_topic: /imu/raw_entry
    format: [quat_x, quat_y, quat_z, quat_w]
```

| Key | Required | Meaning |
|---|---|---|
| `type` | yes | The node type. It must exist in this section's registry; if it doesn't, the error message lists the ones that do. |
| `name` | yes | What it means depends on the node; see below. |
| `config` | no | A mapping of settings for this node type. A missing required key fails at startup. Unknown keys are ignored, so a misspelled optional key silently falls back to its default. |

| Node | `name` is |
|---|---|
| sources, loaders, frame transforms, `lag_estimation` | the topic the node publishes on |
| `approx_time_sync` | only a label; it publishes on `config.output_topic` |
| visuals | the Rerun entity path the node logs to, which `layout` refers to |
| `rmse` | a label used in its report heading |

Names are free-form strings. The convention is path-like (`/sensor/quantity`), and for visuals the structure matters, because Rerun treats entity paths as a tree.

## Wiring nodes together

Nodes connect through topics. A node publishes on a topic (normally its `name`) and subscribes to the topics named in its `config`: `input_topic` for most nodes, `input_topics` for `approx_time_sync`, and `sync_node` for `rmse`. A topic can have any number of publishers and subscribers.

```yaml
loaders:
  - type: orientation
    name: /imu/orientation                      # publishes on /imu/orientation
    config: { input_topic: /imu/raw_entry, format: [quat_x, quat_y, quat_z, quat_w] }
filters:
  - type: orientation_frame_transform
    name: /imu/orientation_world                # publishes on /imu/orientation_world
    config: { input_topic: /imu/orientation }   # subscribes to the loader above
```

After building, the broker checks that every topic someone subscribes to has a publisher and that every published topic has a subscriber. A violation prints a line like this and the run carries on:

```
WARNING: Topic '/imu/orientaton' has subscriber(s) ['/imu/orientation_world'] but no publisher
```

A warning almost always means a typo in a topic name. Nothing else is checked. In particular, message types aren't: connecting a `Position` stream to an `orientation_frame_transform` builds fine and fails when the first message arrives. The [node catalog](nodes/README.md#what-can-feed-what) lists what each node consumes and produces.

Running with `-g` writes `pipeline_graph.svg`, a left-to-right drawing of which node feeds which. Its boxes are node names; for an `approx_time_sync` that's the label, not the output topic.

## The `visuals` section

`visuals` has two keys. `nodes` is a list of visual entries, like any other section. `layout` describes the Rerun window and is turned into a Rerun blueprint.

```yaml
visuals:
  nodes:
    - { type: cube, name: /robot/body, config: { input_topic: /robot/pose } }
    - { type: cube, name: /robot/imu_body, config: { input_topic: /robot/pose_imu } }
    - { type: time_series, name: /robot/ground_truth/orientation, config: { input_topic: /robot/orientation_sensor_to_world } }
  layout:
    - type: vertical
      contents:
        - type: spatial3d
          contents: ["/robot/body", "/robot/imu_body"]
        - type: timeseries
          contents: ["/robot/ground_truth/orientation"]
```

### Layout

`layout` is a list, but only its **first item** is used, and that item must be a container.

**Containers** arrange the items in their `contents`, which can be containers or views:

| `type` | Arrangement |
|---|---|
| `vertical` | stacked top to bottom |
| `horizontal` | side by side |
| `grid` | a grid |
| `tabs` | one tab per item |

**Views** display entities. Their `contents` is a list of entity paths, that is, visual node `name`s:

| `type` | Rerun view | Status |
|---|---|---|
| `spatial3d` | `Spatial3DView` | implemented |
| `timeseries` | `TimeSeriesView` | implemented |
| `spatial2d`, `text_log`, `text_document`, `bar_chart`, `tensor` | | listed by the factory but not implemented: using one fails at startup with a `KeyError` |

A view's `contents` isn't a list of things to show. The factory takes the **common parent path** of the listed paths, uses it as the view's origin, and the view then shows everything under that origin:

| `contents` | Origin (and view title) | Shows |
|---|---|---|
| `["/robot/imu/orientation"]` | `/robot/imu/orientation` | that time series |
| `["/robot/body", "/robot/imu_body"]` | `/robot` | everything under `/robot` |
| `[]` | `/` | everything |

What follows from that:

- Give entities that belong together a common prefix, and keep unrelated ones out of it. In the bundled config the 3D view's origin is `/robot`, which also contains the two orientation time series. That's harmless only because a 3D view doesn't draw scalars.
- A `name` on a view is ignored. The view is titled with its origin path, so the bundled config's `name: World` has no effect.
- Paths aren't checked against the visual nodes. A typo gives you an empty view, not an error.
- While building, the factory prints each view's type and contents to the console. That output is expected.

## Nested children

Any entry's `config` can contain a `children` list of entries from the same section. They're built (recursively) before their parent, exactly as if they were listed directly in the section, so you can keep related nodes together:

```yaml
visuals:
  nodes:
    - type: time_series
      name: /plots/position
      config:
        input_topic: /optitrack/position
        children:
          - type: time_series
            name: /plots/orientation
            config: { input_topic: /optitrack/orientation }
```

Children must be types registered in the same section. The parent still receives the `children` key in its `config`; the built-in nodes ignore it. Error messages for a child give its index within `children`, not its position in the file.

## File paths

Relative paths, such as a CSV source's `filepath`, are resolved from the directory you run the command in, not from the config file's directory. Run from the repository root, or use absolute paths.

## Errors and what they mean

Errors at startup stop the run before any data flows:

| Message | Cause |
|---|---|
| `ConfigError: <file>: unknown top-level section(s) [...]` | A top-level key that isn't one of the five sections. |
| `ConfigError: <file>:<section>[i]: missing required 'type' field` (or `'name' field`) | An entry without `type` or `name`. |
| `ConfigError: <file>:<section>[i]: unknown <kind> type '...'. Available: ...` | A misspelled type, or a type that belongs to a different section. |
| `ConfigError: <file>:<section>[i]: failed to construct '...' (...) from config {...}: '<key>'` | A required config key is missing; the last part is its name. Any other text after the final colon comes from the node's own validation. |
| `SyntaxError: 'layout', needs to be defined with arrangement.` | No `visuals` section, or no `layout` in it. |
| `RuntimeError: Layout cannot be None` | `visuals:` is present but empty. |
| `AttributeError: 'list' object has no attribute 'get'` | `visuals` is written as a list (the older format) instead of a mapping with `nodes` and `layout`. |
| `KeyError: 'Type ..., does not exist in the blueprint factories configuration. ...'` | A view type that isn't implemented yet, or an unknown container type. |
| `KeyError: 'Type ... is not a valid type for containers or views.'` | An item in a container's `contents` with an unknown `type`. |
| `AttributeError: 'str' object has no attribute 'get'` | The first `layout` item is a view instead of a container. |

Errors while running happen on the first message that hits the problem. The run stops and no report is written.

| Error | Typical cause |
|---|---|
| `KeyError: '<column>'` | A loader's `format` names a column that isn't in the file. |
| `IndexError` in a time parser | A `time.keys` column isn't in the file. |
| `ValueError` from `int()` or `float()` | A non-numeric cell, or a timestamp that isn't integer text. |
| `AttributeError` or `TypeError` in a node | The node got a message type it doesn't handle, such as a single message where a tuple was expected. |

## Building a pipeline step by step

1. **Sources.** Add one `csv` entry per file, with its `filepath`, timestamp column(s) and time parser.
2. **Loaders.** Add one loader per quantity you need from each source, naming the columns.
3. **Frames.** If a sensor doesn't share a frame with the viewer (right-handed, Z-up) or with the other sensors, add frame transforms. See [frames and conventions](nodes/filters.md#frames-and-conventions).
4. **Sync.** Wherever a consumer needs several streams at once (a pose, a comparison between sensors), add an `approx_time_sync`, listing its inputs in the order the consumer expects.
5. **Visuals and layout.** Add visual nodes, then place their names in the layout.
6. **Reports.** Add any end-of-run analysis.
7. **Run with `-g`.** Fix every warning, check the graph, then look at the result in Rerun.
