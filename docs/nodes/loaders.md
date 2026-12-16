# Loaders

Loaders turn the raw rows a source publishes into typed messages the rest of the pipeline understands. A loader subscribes to one source's topic, reads the columns named in its `format`, converts them with `float()`, and publishes the result on its own `name` with the row's timestamp.

Several loaders can read from the same source. The bundled config takes both a position and an orientation from the OptiTrack rows.

## `position`

`PositionLoader` in `builtin/data_loaders/position.py`

| Key | Type | Default | Description |
|---|---|---|---|
| `input_topic` | string | required | The topic of the source to read, i.e. the source's `name`. |
| `format` | list of 3 strings | required | The column names for x, y and z, in that order. |

Consumes `RawEntry`. Publishes `Position(x, y, z, timestamp_ns)` on `name`.

```yaml
loaders:
  - type: position
    name: /optitrack/position
    config:
      input_topic: /optitrack/raw_entry
      format: [pos_x, pos_y, pos_z]
```

## `orientation`

`OrientationLoader` in `builtin/data_loaders/orientation.py`

| Key | Type | Default | Description |
|---|---|---|---|
| `input_topic` | string | required | The topic of the source to read. |
| `format` | list of 4 strings | required | The column names for the quaternion's x, y, z and w, in that order. |

Consumes `RawEntry`. Publishes `Orientation(x, y, z, w, timestamp_ns)` on `name`.

Quaternions are scalar-last (x, y, z, w) throughout the project, the same convention as SciPy and Rerun. If a log stores w first, list the columns in x, y, z, w order anyway: `format` maps each component to a column, so the column order in the file doesn't matter.

```yaml
loaders:
  - type: orientation
    name: /imu/orientation
    config:
      input_topic: /imu/raw_entry
      format: [quat_x, quat_y, quat_z, quat_w]
```

## Things to know

- The length of `format` is checked at startup (3 for `position`, 4 for `orientation`), but the column names aren't. A name that isn't in the file raises a `KeyError` when the first row arrives.
- An empty cell or non-numeric text raises a `ValueError` from `float()`.
- Quaternions are passed through as they are, without normalising them. Frame transforms and `rmse` assume unit quaternions.
- Values aren't converted to other units. A cube's `size`, for example, is in whatever unit the position columns use.
- Columns that aren't in `format` are ignored, including quality flags such as OptiTrack's `tracking_valid`.

## Adding a loader

See [Building nodes: loaders](../building-nodes.md#loaders). Its example is a `scalar` loader that turns any column into a plottable `Point`.
