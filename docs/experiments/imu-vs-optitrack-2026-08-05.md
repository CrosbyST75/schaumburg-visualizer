# Experiment: IMU orientation vs. OptiTrack ground truth

| | |
|---|---|
| **Status** | In progress. The heading calibration is hand-tuned, and lag estimation is switched off. |
| **Config** | [`config.yaml`](../../config.yaml) |
| **Data** | One take, recorded 2026-08-05 at 15:34:38 CDT, about 2 minutes long |
| **Documented at** | commit `83074d2` |

## Goal

Find out how well the orientation reported by an ISM6HG256X IMU matches OptiTrack motion capture on the same rigid body. The comparison is visual, by drawing both orientations in one 3D scene, and quantitative, through the angular error between them (RMSE) and the time offset between the two streams.

## Data

Both logs are in `data/` and cover the same take.

| | OptiTrack | IMU |
|---|---|---|
| File | `OrinSync_Take 2026-08-05 03.34.38 PM.csv` | `ism6hg256x_2026-08-05_15-34-38.csv` |
| Rows | 14,400 | 14,115 |
| Rate | 120 Hz | about 117.6 Hz |
| Timestamp columns | `point_a_windows_time_ns` (parser `epoch_ns`) | `timestamp_s` and `timestamp_ns` (parser `ns`) |
| Columns used | `pos_x`, `pos_y`, `pos_z`, `rot_x`, `rot_y`, `rot_z`, `rot_w` | `quat_x`, `quat_y`, `quat_z`, `quat_w` |
| Columns not used | `frame_number`, `point_a_windows_time_iso`, `rigid_body_id`, `tracking_valid`, `arrival_sequence`, `callback_thread_id`, `callback_thread_name`, `callback_entry_monotonic_ns` | `hsb_time`, `packet_seq_num`, `gravity_x/y/z`, `linear_x/y/z` |

Both sets of timestamps are nanoseconds since the Unix epoch. The take runs from 20:34:38.6 to 20:36:38.6 UTC, and the IMU's first sample is 8 ms earlier than OptiTrack's.

The body is still for the first 10 seconds or so, then moves around the capture volume, covering about 3.9 m by 3.8 m horizontally while its height changes by about 0.25 m. OptiTrack positions are Y-up: height is the `pos_y` column.

Quirks in the data:

- One OptiTrack frame, about 114.4 s into the take (`frame_number` 13722), has `tracking_valid = False`. The loaders don't read that column, so the frame is used like any other.
- OptiTrack's `frame_number` restarts at 0 on the fifth row. Nothing in the pipeline uses it.
- The IMU's `hsb_time` is a local-time string (`03:34:38.604546 PM CDT`), not ISO 8601, so it can't be used with the `iso` parser.

## Pipeline

```mermaid
flowchart LR
  optraw["csv<br/>/optitrack/raw_entry"]
  imuraw["csv<br/>/imu/raw_entry"]
  optpos["position<br/>/optitrack/position"]
  optrot["orientation<br/>/optitrack/orientation"]
  imurot["orientation<br/>/imu/orientation"]
  wpos["position transform, left<br/>/robot/position_sensor_to_world"]
  orot1["orientation transform, left<br/>.../orientation_sensor_to_world_pre"]
  orot2["orientation transform, right<br/>/robot/orientation_sensor_to_world"]
  irot1["orientation transform, left<br/>.../imu_sensor_to_world_pre_pre"]
  irot2["orientation transform, right<br/>.../imu_sensor_to_world_pre"]
  irot3["orientation transform, right<br/>/robot/imu_sensor_to_world"]
  s1{{"sync to /robot/pose"}}
  s2{{"sync to /robot/pose_imu"}}
  s3{{"sync to /robot/orientation_errors"}}
  c1["cube, green<br/>/robot/body"]
  c2["cube, red<br/>/robot/imu_body"]
  t1["time_series<br/>/robot/ground_truth/orientation"]
  t2["time_series<br/>/robot/imu/orientation"]
  r1["rmse<br/>/report/rmse"]
  optraw --> optpos
  optraw --> optrot
  imuraw --> imurot
  optpos --> wpos
  optrot --> orot1 --> orot2
  imurot --> irot1 --> irot2 --> irot3
  wpos --> s1
  wpos --> s2
  orot2 --> s1
  orot2 --> s3
  orot2 --> t1
  irot3 --> s2
  irot3 --> s3
  irot3 --> t2
  s1 --> c1
  s2 --> c2
  s3 --> r1
```

| Stage | Topics | What happens |
|---|---|---|
| Sources | `/optitrack/raw_entry`, `/imu/raw_entry` | Stream the two CSV files. |
| Loaders | `/optitrack/position`, `/optitrack/orientation`, `/imu/orientation` | Pick out OptiTrack's position and orientation and the IMU's quaternion. |
| Frame transforms | `/robot/position_sensor_to_world`, `/robot/orientation_sensor_to_world`, `/robot/imu_sensor_to_world`, plus the `_pre` and `_pre_pre` steps | Bring both sensors into the viewer's Z-up world frame and a shared body frame (see [frame alignment](#frame-alignment)). |
| Sync | `/robot/pose`, `/robot/pose_imu`, `/robot/orientation_errors` | Pair samples: OptiTrack position with OptiTrack orientation; OptiTrack position with IMU orientation; IMU orientation with OptiTrack orientation, in that order. |
| Visuals | `/robot/body`, `/robot/imu_body`, two time series | Draw both poses in one 3D view and plot each orientation's quaternion. |
| Report | `/report/rmse` | Compute the angular error between the two orientations. |

The IMU only measures orientation, so the red IMU cube borrows OptiTrack's position. The two cubes are always in the same place; only their rotations differ.

## Frame alignment

Before the sensors can be compared, both have to be expressed in the same world frame (the viewer's right-handed, Z-up frame) and the same body frame. The [filters reference](../nodes/filters.md#frames-and-conventions) explains the left (world-frame) and right (body-frame) conventions used here.

| Stream | Node | Side | Rotation | Purpose |
|---|---|---|---|---|
| OptiTrack position | `/robot/position_sensor_to_world` | left | +90° about X | Y-up to Z-up |
| OptiTrack orientation | `/robot/orientation_sensor_to_world_pre` | left | +90° about X | Y-up to Z-up, matching the position |
| | `/robot/orientation_sensor_to_world` | right | 180° about X | Moves the rigid body's axes onto the shared body frame |
| IMU orientation | `/robot/imu_sensor_to_world_pre_pre` | left | 107.0° about Z | Heading offset between the IMU and the OptiTrack world (the "magic number") |
| | `/robot/imu_sensor_to_world_pre` | right | +90° about Y | Body-axis remap, part 1 |
| | `/robot/imu_sensor_to_world` | right | −90° about Z | Body-axis remap, part 2 |

Together, the IMU's two right-hand steps are a signed permutation of its axes: the shared body frame's x, y and z axes are the IMU's −y, −z and +x.

### The heading offset

An IMU's heading reference isn't tied to the motion-capture world, so after the fixed rotations there's still an unknown rotation about the vertical axis between the two sensors. It was found by hand: tuned until the two cubes lined up (commit `e65bfa0`), then adjusted so the matrix's determinant is exactly 1 (commit `e43af58`). The offset can change between recording sessions, so it should be checked for every new take.

### Recomputing the heading offset

While the body is still, the only difference between the two orientations (after the body remaps) should be the heading offset. This script estimates it from the first 2 seconds of the take, which are stationary, and prints a matrix that can be pasted into `/robot/imu_sensor_to_world_pre_pre`. Run it from the repository root:

```python
"""Estimate the IMU heading offset from the stationary start of a take."""
import csv

import numpy as np
from scipy.spatial.transform import Rotation as R

OPTITRACK_CSV = "data/OrinSync_Take 2026-08-05 03.34.38 PM.csv"
IMU_CSV = "data/ism6hg256x_2026-08-05_15-34-38.csv"
STILL_S = 2.0  # length of the stationary period at the start of the take


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def matrix(m):
    return R.from_matrix(np.array(m, dtype=float))


opti = rows(OPTITRACK_CSV)
t_opti = np.array([int(r["point_a_windows_time_ns"]) for r in opti])
q_opti = R.from_quat([[float(r[k]) for k in ("rot_x", "rot_y", "rot_z", "rot_w")] for r in opti])

imu = rows(IMU_CSV)
t_imu = np.array([int(r["timestamp_s"]) * 10**9 + int(r["timestamp_ns"]) for r in imu])
q_imu = R.from_quat([[float(r[k]) for k in ("quat_x", "quat_y", "quat_z", "quat_w")] for r in imu])

# The same chains as config.yaml, minus the heading offset being solved for
opti_world = matrix([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) * q_opti * matrix([[1, 0, 0], [0, -1, 0], [0, 0, -1]])
imu_body = q_imu * matrix([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]) * matrix([[0, 1, 0], [-1, 0, 0], [0, 0, 1]])

# Pair each IMU sample in the stationary window with the nearest OptiTrack sample
still = t_imu < t_imu[0] + STILL_S * 1e9
nearest = np.abs(t_opti[None, :] - t_imu[still, None]).argmin(axis=1)
offset = (opti_world[nearest] * imu_body[still].inv()).mean()

yaw, pitch, roll = offset.as_euler("ZYX", degrees=True)
print(f"offset: yaw {yaw:.2f} deg, pitch {pitch:.2f} deg, roll {roll:.2f} deg")
print("rotation_matrix:", np.round(R.from_euler("Z", yaw, degrees=True).as_matrix(), 4).tolist())
```

On this take it prints a yaw of about 109.1°, with pitch and roll under 1°. That's about 2° more than the hand-tuned 107.0°, which matches the error the report shows at the start of the take (see [observations](#observations-so-far)).

## Running it

1. Set up the environment as described in the [README](../../README.md#quick-start).
2. From the repository root, run:

   ```bash
   python -m src.schaumburg_visualizer.main config.yaml -g
   ```

3. Check the console. There should be no `WARNING` lines. The layout factory prints the three views' types and contents, and each source prints `Opening ...`.
4. The replay takes about 10 seconds. When it finishes, `report.pdf` and `pipeline_graph.svg` are in the repository root.

### Reading the output

In the Rerun Viewer, select the `time` timeline to scrub through the take.

- **3D view (top).** The green cube is OptiTrack, the ground truth. The red cube is the IMU's orientation, placed at OptiTrack's position. With perfect calibration and a perfect IMU they would coincide, so any rotation between them is orientation error. The view is titled `/robot`, the common parent of its contents.
- **Time series (bottom).** The left plot is OptiTrack's quaternion (`/robot/ground_truth/orientation`) and the right plot is the IMU's (`/robot/imu/orientation`), both after the frame transforms. A quaternion and its negative are the same rotation, so in general two such plots can differ by an overall sign and still agree. On this take the signs always match, so the plots can be compared component by component.

`report.pdf` has one section, "Orientation RMSE: /report/rmse": the overall RMSE, a plot of the error at every sample with a histogram, and a table of statistics.

### Switching on lag estimation

The `lag_estimation` block at the bottom of `config.yaml` is commented out. To use it, uncomment it and change `hops_s` to `hop_s` (the misspelled key is ignored). It doesn't write a PDF section, so also add a plot of its output:

```yaml
reports:
  - type: lag_estimation
    name: /report/lag
    config:
      input_topic: /robot/orientation_errors   # (IMU, OptiTrack): a positive lag means OptiTrack is later
      window_s: 10
      hop_s: 1

visuals:
  nodes:
    # ...the existing nodes...
    - type: time_series
      name: /report/lag_ms
      config:
        input_topic: /report/lag
  layout:
    - type: vertical
      contents:
        # ...the existing views...
        - type: timeseries
          contents: ["/report/lag_ms"]
```

## Reference run

Use these numbers to check that a change to the code or the config hasn't changed the results by accident. Measured at commit `83074d2` with Python 3.14.6, rerun-sdk 0.46.1, numpy 2.5.5 and scipy 1.18.1.

| Quantity | Value |
|---|---|
| Pairs on `/robot/pose` (OptiTrack position and orientation) | 14,399, none dropped |
| Pairs on `/robot/pose_imu` and on `/robot/orientation_errors` | 14,113, with 287 OptiTrack samples dropped |
| Orientation RMSE | 6.00° |
| Mean, median, 95th percentile and maximum error | 5.62°, 5.97°, 8.05°, 8.96° |
| Lag, when switched on as above | 72 accepted estimates, median 15.3 ms, range 13.1 to 19.5 ms |
| Run time | about 10 s |

The dropped samples are expected. OptiTrack runs at 120 Hz and the IMU at about 117.6 Hz, so about one OptiTrack sample in fifty has no IMU partner. Each sync also holds back its final pair at the end of the stream (see [approx_time_sync](../nodes/filters.md#approx_time_sync)).

## Observations so far

These come from the reference run and from extra analysis of the same CSV files in a separate script; the yaw and tilt split and the lag cross-check aren't part of the pipeline.

- **The error is almost all heading.** Splitting the remaining rotation between the sensors into a rotation about the world's vertical axis (yaw) and a tilt of that axis: the yaw error grows steadily from about 2.3° in the first seconds to about 7.9° at the end, while the tilt stays under about 2°. That points to heading drift on top of a small initial heading offset. A mounting (body-frame) error would generally show up as tilt as well, as the body turns.
- **The hand-tuned offset is about 2° off for this take.** Recomputing it from the stationary start gives 109.1° instead of 107.0°, which accounts for the initial 2° or so of yaw error.
- **The lag value needs care.** The lag estimator reports about 15 ms, with OptiTrack later. A cross-check that compares rotation increments shows the apparent lag depends on the time scale of the motion: about +16 ms when comparing 10 ms increments, falling to about −5 ms for 200 ms increments. So the offset between the streams isn't a pure delay (the two outputs may be filtered differently), and a single lag number is a simplification. Shifting the IMU stream by +15 ms left the RMSE essentially unchanged, at 6.01° instead of 6.00°.

## Open items
- Create a node that can do this calibration itself instead of using a one-off script like this. The heading will be different every time so ideally we are not doing this by hand for every experiment.
- Replace the hand-tuned heading offset with a computed one, either from a calibration node or by running the script above for each take.
- Decide how to handle heading drift, for example by reporting yaw and tilt error separately.
- Give `lag_estimation` a PDF section, and find out why the apparent lag depends on time scale before correcting for it.
- If a lag correction turns out to be meaningful, add a `time_offset` filter (the worked example in [building-nodes.md](../building-nodes.md)) to apply it.
- Plot the RMSE figure against time instead of sample index.
- Skip frames with `tracking_valid = False`.
- Flush each `approx_time_sync` at the end of the stream so the last pair isn't lost.
