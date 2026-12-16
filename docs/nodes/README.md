# Node catalog

Every entry in a config's `sources`, `loaders`, `filters`, `visuals.nodes` and `reports` sections becomes one node. The entry's `type` selects the node class, and its `name` and `config` are passed to the constructor. This page lists every built-in type; the category pages have the full reference for each one.

| Category | Page |
|---|---|
| Sources | [sources.md](sources.md) |
| Loaders | [loaders.md](loaders.md) |
| Filters | [filters.md](filters.md) |
| Visuals | [visuals.md](visuals.md) |
| Reports | [reports.md](reports.md) |

## All built-in nodes

| Section | `type` | Consumes | Produces | Reference |
|---|---|---|---|---|
| `sources` | `csv` | a CSV file | `RawEntry` on `name` | [csv](sources.md#csv) |
| `loaders` | `position` | `RawEntry` | `Position` on `name` | [position](loaders.md#position) |
| `loaders` | `orientation` | `RawEntry` | `Orientation` on `name` | [orientation](loaders.md#orientation) |
| `filters` | `position_frame_transform` | `Position` | `Position` on `name` | [position_frame_transform](filters.md#position_frame_transform) |
| `filters` | `orientation_frame_transform` | `Orientation` | `Orientation` on `name` | [orientation_frame_transform](filters.md#orientation_frame_transform) |
| `filters` | `approx_time_sync` | timestamped messages from two or more topics | a tuple on `output_topic` | [approx_time_sync](filters.md#approx_time_sync) |
| `visuals` | `cube` | `(Position, Orientation)` tuple | a box at entity `name` | [cube](visuals.md#cube) |
| `visuals` | `time_series` | `Position`, `Orientation` or `Point` | scalar plots under entity `name` | [time_series](visuals.md#time_series) |
| `visuals` | `spatial_view` | `(Position, Orientation)` tuple | same as `cube` (legacy) | [spatial_view](visuals.md#spatial_view-legacy) |
| `reports` | `rmse` | `(Orientation, Orientation)` tuple | a PDF section | [rmse](reports.md#rmse) |
| `reports` | `lag_estimation` | `(Orientation, Orientation)` tuple | `Point` (`lag_ms`) on `name` | [lag_estimation](reports.md#lag_estimation) |

## What can feed what

Nodes don't declare their input and output types, so nothing stops you from connecting incompatible nodes; the mistake shows up as an error on the first message. Use this table when wiring:

| Message | Produced by | Can be consumed by |
|---|---|---|
| `RawEntry` | `csv` | `position`, `orientation` |
| `Position` | `position`, `position_frame_transform` | `position_frame_transform`, `approx_time_sync`, `time_series` |
| `Orientation` | `orientation`, `orientation_frame_transform` | `orientation_frame_transform`, `approx_time_sync`, `time_series` |
| `Point` | `lag_estimation` | `time_series`, `approx_time_sync` |
| `(Position, Orientation)` | `approx_time_sync` with a position topic, then an orientation topic | `cube`, `spatial_view` |
| `(Orientation, Orientation)` | `approx_time_sync` with two orientation topics | `rmse`, `lag_estimation` |

Tuples are unpacked by position, so the order of an `approx_time_sync`'s `input_topics` is part of the contract with whatever consumes it. A tuple can't be fed to another sync, a frame transform or a `time_series`.

## Conventions shared by every node

- **`name` is the output topic**, with three exceptions: `approx_time_sync` publishes on its `output_topic`, visuals publish nothing (their `name` is a Rerun entity path), and `rmse` publishes nothing (its `name` appears in the report heading).
- **Inputs are named in `config`**: `input_topic` for most nodes, `input_topics` for `approx_time_sync`, `sync_node` for `rmse`.
- **Missing required keys fail at startup** with a `ConfigError` that names the config file, section and entry index.
- **Unknown keys are ignored.** A misspelled optional key falls back to its default without a warning.
- **Timestamps pass through.** Loaders copy the row's timestamp and filters keep it, so every message carries the time it was recorded, in nanoseconds since the Unix epoch.

To add your own node type, see [building-nodes.md](../building-nodes.md).
