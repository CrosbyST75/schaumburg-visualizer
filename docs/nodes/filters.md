# Filters

Filters sit between the loaders and the visuals and reports. They receive typed messages, change or combine them, and publish the result. Filters can be chained, since a filter can subscribe to another filter's topic, and they're optional: a visual can subscribe to a loader directly.

| `type` | What it does |
|---|---|
| [`position_frame_transform`](#position_frame_transform) | Applies a 4×4 homogeneous transform to positions. |
| [`orientation_frame_transform`](#orientation_frame_transform) | Rotates orientations into another world frame or body frame. |
| [`approx_time_sync`](#approx_time_sync) | Groups messages from several topics whose timestamps are close together. |

## Frames and conventions

The viewer's world frame is right-handed and Z-up: `main.py` logs `rr.ViewCoordinates.RIGHT_HAND_Z_UP` at the root before anything else. Frame transforms are how you bring each sensor's data into that frame, and into a body frame shared with the other sensors, before it is synced or displayed.

An orientation here is the rotation that takes a vector from the body (sensor) frame to the world frame, `v_world = R · v_body`. That's how OptiTrack rigid-body orientations and Rerun's `Transform3D` are defined. With that convention there are two kinds of correction:

- **World-frame change: multiply on the left, `R' = C · R`.** Use this when a sensor reports in a different world frame, for example Y-up instead of Z-up. `C` maps coordinates in the sensor's world frame to coordinates in the target world frame, so column *i* of `C` is the sensor's world axis *i* written in target coordinates. Positions need the same `C`.
- **Body-frame change: multiply on the right, `R' = R · C`.** Use this when a sensor is mounted rotated relative to the body frame you want to display. `C` maps coordinates in the new body frame to coordinates in the sensor's body frame, so column *i* of `C` is the new body axis *i* written in the sensor's axes.

For example, the bundled OptiTrack log is Y-up (height is the `pos_y` column). To make its +Y the viewer's +Z while keeping +X: sensor X becomes (1, 0, 0), sensor Y becomes (0, 0, 1) and sensor Z becomes (0, −1, 0). Those are the columns of

```
[[1, 0,  0],
 [0, 0, -1],
 [0, 1,  0]]
```

which is a +90° rotation about X, the matrix the bundled config applies on the left to both the OptiTrack positions and orientations.

## `position_frame_transform`

`PositionFrameTransform` in `builtin/processing/frame_transform.py`

| Key | Type | Default | Description |
|---|---|---|---|
| `input_topic` | string | required | Topic of `Position` messages. |
| `transformation_matrix` | 4×4 list of numbers | required | A homogeneous transform, `[[R, t], [0, 0, 0, 1]]`. |
| `side` | `left` | `left` | Only `left` is implemented (see below). |

Consumes `Position`. Publishes `Position` on `name`, computed as `p' = T · [x, y, z, 1]ᵀ`, with the timestamp unchanged. Because the last column is a translation, the transform can also move the origin.

```yaml
filters:
  - type: position_frame_transform
    name: /robot/position_sensor_to_world
    config:
      input_topic: /optitrack/position
      transformation_matrix:
        [[1, 0,  0, 0],
         [0, 0, -1, 0],
         [0, 1,  0, 0],
         [0, 0,  0, 1]]
```

Things to know:

- A `side` other than `left` builds fine but raises `UnboundLocalError` on the first message.
- The matrix's shape isn't checked at startup. A 3×3 matrix fails on the first message.
- Only positions change. To move a whole pose into another frame, pair this with an `orientation_frame_transform` that applies the same rotation on the left, as the bundled config does.

## `orientation_frame_transform`

`OrientationFrameTransform` in `builtin/processing/frame_transform.py`

| Key | Type | Default | Description |
|---|---|---|---|
| `input_topic` | string | required | Topic of `Orientation` messages. |
| `rotation_matrix` | 3×3 list of numbers | identity | The rotation `C`. |
| `side` | `left` or `right` | `left` | `left` is a world-frame change, `q' = c ⊗ q`. Any other value is treated as `right`, a body-frame change, `q' = q ⊗ c`. |

Consumes `Orientation`. Publishes `Orientation` on `name`, with the timestamp unchanged.

At startup, `rotation_matrix` is converted to a quaternion `c` (with its sign chosen so that w ≥ 0). Each incoming quaternion is then combined with it by a Hamilton product, so `left` and `right` correspond to `C · R` and `R · C` above.

```yaml
filters:
  - type: orientation_frame_transform
    name: /robot/orientation_sensor_to_world_pre
    config:
      input_topic: /optitrack/orientation
      side: left
      rotation_matrix:
        [[1, 0,  0],
         [0, 0, -1],
         [0, 1,  0]]
```

### Chaining transforms

Each node applies one rotation on one side, so a world-frame fix plus a body-frame fix takes two nodes. (The bundled config names the intermediate topics `..._pre` and `..._pre_pre`.) Chained rotations compose outwards from the original orientation:

```
q' = c_left2 ⊗ c_left1 ⊗ q ⊗ c_right1 ⊗ c_right2
```

Left and right rotations don't interact, so a left step can come before or after a right step with the same result. The order among several right steps, or among several left steps, does matter.

Things to know:

- `rotation_matrix` must be a proper rotation, with determinant +1. A reflection such as `[[1, 0, 0], [0, 1, 0], [0, 0, -1]]` is rejected at startup with a `ConfigError` mentioning a "Non-positive determinant". A sensor whose frame differs by a mirror (left-handed instead of right-handed) can't be fixed with a rotation; that needs a custom loader.
- Matrices that are close to orthonormal but not exactly, such as a hand-tuned matrix rounded to four decimals, are accepted. SciPy replaces them with the nearest rotation.

## `approx_time_sync`

`AproxTimeSync` in `builtin/processing/await_sync.py`

Groups messages from two or more topics into sets whose timestamps lie within `slop_ns` of each other, and publishes each set as a tuple. Visuals and reports that need several streams at once (a pose made of a position and an orientation, or an error between two sensors) subscribe to its output.

| Key | Type | Default | Description |
|---|---|---|---|
| `input_topics` | list of strings | required | The topics to synchronize. Their order is the order of the output tuple. |
| `output_topic` | string | required | The topic to publish the tuples on. |
| `slop_ns` | integer | `20000000` (20 ms) | The largest allowed spread of timestamps within one set. |
| `max_queue_size` | integer | `100000` | A per-topic safety limit. Past it, the oldest queued message is dropped. |

Consumes any message with a `timestamp_ns` attribute: `Position`, `Orientation`, `Point`, even `RawEntry`. Publishes `(message from topic 0, message from topic 1, ...)` on **`output_topic`**. Unlike every other node, it doesn't publish on its `name`, which is only a label (and is what the `-g` graph shows).

```yaml
filters:
  - type: approx_time_sync
    name: /robot/pose_synced                    # label only
    config:
      input_topics:
        - /robot/position_sensor_to_world       # tuple[0]: Position
        - /robot/orientation_sensor_to_world    # tuple[1]: Orientation
      output_topic: /robot/pose
```

Consumers unpack the tuple by position, which makes the order of `input_topics` part of the contract. `cube` expects `(Position, Orientation)`, `rmse` reads `(ground truth, sensor)`, and `lag_estimation` reports how much later the second stream is than the first.

### How matching works

Each input topic has a queue. When a message arrives, it's appended to its topic's queue, and then, for as long as every queue holds at least one message, the node looks at the queue heads:

1. It finds the oldest head and the spread between the oldest and newest heads.
2. If the message behind the oldest head would be at least as close to the newest head, the oldest head can't be the best match, so it's dropped and the node starts again.
3. If nothing is queued behind the oldest head yet, the node waits for more data.
4. Otherwise, if the spread is within `slop_ns`, the heads are published as one tuple and removed. If it isn't, the oldest head is dropped, since nothing that arrives later can be closer to it.

Every message is used at most once, and each set is the nearest-neighbour match. Because each decision waits until it's provably the best local choice, the result doesn't depend on the order in which the sources happen to publish. It's a simplified version of the ApproximateTime policy in ROS `message_filters`.

### Things to know

- **Mismatched rates cause drops.** Pairing a 120 Hz stream with a 117.6 Hz one leaves about 2% of the faster stream unmatched; in the bundled experiment, 287 of the 14,400 OptiTrack samples. That's expected behaviour, not a bug.
- **The last set is never emitted.** At the end of the input, the final messages wait at step 3 for data that will never come. The node has a `close()` method that tells it to stop waiting, but `main.py` never calls it, so the last message of each input stays queued.
- **Drops are silent.** Dropped and overflowed messages are counted (`stats()` returns `emitted`, `dropped`, `overflowed` and `queued`), but nothing logs or prints the counts.
- **Its output is a tuple**, which has no `timestamp_ns`, so it can't be fed into another sync, a frame transform or a `time_series`.
