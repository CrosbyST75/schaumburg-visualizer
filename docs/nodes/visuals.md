# Visuals

Visual nodes are the pipeline's on-screen sinks. Each one subscribes to a topic and logs what it receives to Rerun. A visual's `name` is its Rerun **entity path**, which is how the [layout](../config.md#layout) places it in a view.

The `visuals` section is a mapping, not a list:

```yaml
visuals:
  nodes:      # visual nodes, documented on this page
    - ...
  layout:     # how the Rerun window is arranged, documented in config.md
    - ...
```

Every visual logs on a timeline called `time`, using each message's own timestamp, so you can scrub through the data in sensor time. An entity only appears on screen if a view in the layout covers its path.

## `cube`

`Cube` in `builtin/sinks/cube.py`

Draws a box, with a set of axes, that follows a pose.

| Key | Type | Default | Description |
|---|---|---|---|
| `input_topic` | string | required | A topic of `(Position, Orientation)` tuples, usually an `approx_time_sync` output. |
| `size` | `[x, y, z]` | `[0.2, 0.2, 0.2]` | The box's **half**-extents (passed to Rerun as `half_sizes`), so the default box is 0.4 units across. |
| `color` | `[r, g, b]`, each 0–255 | `[255, 0, 0]` | The box colour. |
| `fill` | `Solid`, `Transparent` or `Wireframe` | `Solid` | `Transparent` is a see-through fill with wireframe edges. Case-sensitive. |

Consumes a `(Position, Orientation)` tuple. At startup it logs a static `Boxes3D` and a `TransformAxes3D` (axes 0.5 units long) at its entity path. For each message it sets the `time` timeline and logs a `Transform3D` with the position as the translation and the orientation as the rotation.

```yaml
visuals:
  nodes:
    - type: cube
      name: /robot/body
      config:
        input_topic: /robot/pose        # (Position, Orientation) from approx_time_sync
        size: [0.2, 0.2, 0.2]
        color: [0, 255, 0]
        fill: Transparent
```

Things to know:

- Feeding it a single message instead of a tuple fails on the first message with a `TypeError`. A tuple in the wrong order, `(Orientation, Position)`, fails with an `AttributeError`.
- Rerun transforms are hierarchical: anything logged under the cube's path, such as `/robot/body/marker`, moves with the cube.

## `time_series`

`TimeSeries` in `builtin/sinks/time_series.py`

Plots every field of a message against time.

| Key | Type | Default | Description |
|---|---|---|---|
| `input_topic` | string | required | A topic of `Position`, `Orientation` or `Point` messages. |

For each message it sets the `time` timeline and logs one `Scalars` value per field, at `<name>/<field>`: `x`, `y` and `z` for a `Position`; `x`, `y`, `z` and `w` for an `Orientation`; and the `data_name` for a `Point`. Any message that implements the `Series` protocol (`serialize()` and `get_time_ns()`) works.

```yaml
visuals:
  nodes:
    - type: time_series
      name: /robot/imu/orientation
      config:
        input_topic: /robot/imu_sensor_to_world
```

A `timeseries` view whose `contents` is `["/robot/imu/orientation"]` then shows all four quaternion components.

Things to know:

- Tuples from `approx_time_sync` and raw `RawEntry` rows can't be plotted directly; they fail on the first message with an `AttributeError`.
- There are no styling options yet. Rerun picks the line colours.

## `spatial_view` (legacy)

`Spatial_View` in `builtin/sinks/spatial_view.py`

Identical to `cube` (same keys, same logging), plus a `blueprint()` method left over from when each visual created its own Rerun view. Since the `layout` section was added, `main.py` no longer calls `blueprint()`. Use `cube` in new configs.

## Adding a visual

See [Building nodes: visuals](../building-nodes.md#visuals). If you also need a Rerun view type the layout doesn't support yet, that's covered there too.
