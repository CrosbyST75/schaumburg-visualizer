# Schaumburg Visualizer
A config-driven pipeline for replaying multi-sensor robotics logs into [Rerun](https://rerun.io). One YAML file describes where the data comes from, how to parse it, how to transform and time-align it, and how to display it. The visualizer builds that pipeline, streams the data through it, and writes a PDF report at the end.

<p align="center">
  <img width="520" alt="Schaumburg Visualizer screenshot" src="https://github.com/user-attachments/assets/d65cd5a5-6eee-4646-b7e4-6f7c38eda63c" />
</p>

## Why

Robotics data comes in many shapes: different sensors, file formats, clocks and coordinate frames. A one-off plotting script works until the log format changes or a new sensor shows up, and then it becomes the bottleneck. Here, those changes are config edits:

- **Swap a log** by changing one `filepath`. Everything downstream keeps working.
- **Add a sensor** with a new `sources` and `loaders` entry. No code changes.
- **Fix frames and clocks declaratively.** Frame transforms and approximate time sync are nodes you wire up in YAML.
- **Show the same data many ways.** Any number of visuals and reports can subscribe to the same stream.

## Quick start

You need:

- **Python 3.14 or newer.** The code relies on 3.14's deferred evaluation of annotations; on 3.12 it fails at import with `NameError: name 'Broker' is not defined`.
- **A desktop session.** The visualizer opens the Rerun Viewer in its own window.

```bash
git clone https://github.com/CrosbyST75/schaumburg-visualizer.git
cd schaumburg-visualizer
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -m src.schaumburg_visualizer.main config.yaml
```
This runs the bundled experiment, which compares an IMU's orientation against OptiTrack motion capture ([process doc](docs/experiments/imu-vs-optitrack-2026-08-05.md)). The Rerun Viewer opens with a 3D view and two time-series plots, the two CSV logs stream through the pipeline (about 10 seconds for this 2-minute capture), and `report.pdf` is written to the current directory when they finish.

## Command line

```
python -m src.schaumburg_visualizer.main CONFIG_FILE [-g]
```

| Argument | Meaning |
|---|---|
| `CONFIG_FILE` | The pipeline YAML to build and run. |
| `-g` | Also write `pipeline_graph.svg`, a drawing of which node feeds which. |

Run it from the repository root. The code imports itself as `src.schaumburg_visualizer`, and relative paths in a config (such as a CSV `filepath`) are resolved against the current directory.

A run produces:

| Output | Where | Notes |
|---|---|---|
| Rerun Viewer | a spawned window (app id `demo`) | Data is logged on the `time` timeline using each message's own timestamp. Scrub that timeline to replay. |
| `report.pdf` | current directory | One section per `reports` entry. Written even when there are none, and overwritten on every run. |
| `pipeline_graph.svg` | current directory | Only with `-g`. |
| `WARNING: ...` lines | console | A topic with a publisher but no subscriber, or the reverse. Usually a typo in a topic name. |

## How it works

A run builds a graph of **nodes** that pass messages to each other over named **topics**, in the style of ROS. Each top-level section of the config holds one kind of node:

```mermaid
flowchart LR
  S["sources<br/>read raw rows"] --> L["loaders<br/>parse typed messages"]
  L --> F["filters<br/>transform, time-sync"]
  L --> V["visuals<br/>log to Rerun"]
  F --> V
  F --> R["reports<br/>write PDF sections"]
```

| Section | Role | Built-in `type`s |
|---|---|---|
| `sources` | Read data and publish raw rows. | `csv` |
| `loaders` | Turn raw rows into typed messages (position, orientation). | `position`, `orientation` |
| `filters` | Transform, delay or combine messages. | `position_frame_transform`, `orientation_frame_transform`, `approx_time_sync` |
| `visuals` | Log messages to Rerun. Also holds the viewer `layout`. | `cube`, `time_series`, `spatial_view` (legacy) |
| `reports` | Collect data during the run and write a PDF section at the end. | `rmse`, `lag_estimation` |

Nodes are wired by topic name. A node publishes on the topic given by its `name` and subscribes to the topics named in its config (`input_topic`, or `input_topics` for a sync). Any number of nodes can publish or subscribe to the same topic, so one stream can feed several visuals and reports. The one exception to "`name` is the output topic" is `approx_time_sync`, which publishes on its `output_topic`.

## A minimal config

This config streams the OptiTrack log in `data/`, pairs every position with its orientation, and draws a box that follows the tracked body next to a plot of its quaternion:

```yaml
sources:
  - type: csv
    name: /mocap/raw
    config:
      filepath: "./data/OrinSync_Take 2026-08-05 03.34.38 PM.csv"
      time: { keys: ["point_a_windows_time_ns"], type: epoch_ns }

loaders:
  - type: position
    name: /mocap/position
    config: { input_topic: /mocap/raw, format: [pos_x, pos_y, pos_z] }
  - type: orientation
    name: /mocap/orientation
    config: { input_topic: /mocap/raw, format: [rot_x, rot_y, rot_z, rot_w] }

filters:
  - type: approx_time_sync
    name: /mocap/pose_sync          # label only
    config:
      input_topics: [/mocap/position, /mocap/orientation]   # cube expects (position, orientation)
      output_topic: /mocap/pose

visuals:
  nodes:
    - type: cube
      name: /world/body
      config: { input_topic: /mocap/pose, color: [0, 255, 0] }
    - type: time_series
      name: /plots/orientation
      config: { input_topic: /mocap/orientation }
  layout:
    - type: horizontal
      contents:
        - type: spatial3d
          contents: ["/world/body"]
        - type: timeseries
          contents: ["/plots/orientation"]
```

The bundled data is in OptiTrack's Y-up frame while the viewer is Z-up, so this box moves around on its side. [`config.yaml`](config.yaml) adds frame-transform filters to fix that. See the [configuration reference](docs/config.md) for the full format and the [node catalog](docs/nodes/README.md) for every node's settings.

## Project layout

```
config.yaml                    the current experiment's pipeline
data/                          the experiment's CSV logs
docs/                          documentation (see below)
src/schaumburg_visualizer/
├── main.py                    CLI entry point: build, validate, run, write the report
├── builder.py                 YAML -> nodes + Rerun blueprint
├── graph_render.py            the -g dependency graph
├── core/                      Broker, Publisher, Subscription, Node, node registry
├── messages/                  message dataclasses (RawEntry, Position, Orientation, Point)
├── timeparsers/               timestamp parsers used by sources
├── builtin/                   built-in nodes, discovered automatically at startup
│   ├── sources/               csv
│   ├── data_loaders/          position, orientation
│   ├── processing/            frame transforms, approx_time_sync
│   ├── sinks/                 cube, time_series, spatial_view
│   └── reports/               rmse, lag_estimation
└── utils/                     layout -> blueprint factory, PDF builder
```

`scratch.py` and `src/schaumburg_visualizer/pdf_test.py` are scratch scripts that the pipeline doesn't use, and `pipeline_graph.svg` is a committed `-g` output.

## Documentation

| Doc | What's in it |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | How a run works: broker and topics, nodes, registry, builder, execution model, Rerun and reports, known limitations. |
| [Configuration reference](docs/config.md) | The YAML format: sections, entries, wiring, layout, nested children, error messages. |
| [Node catalog](docs/nodes/README.md) | Every built-in node, its config keys, and the messages it consumes and produces. |
| [Building nodes](docs/building-nodes.md) | How to write, register, test and document a new node, with worked examples. |
| [Experiment: IMU vs. OptiTrack](docs/experiments/imu-vs-optitrack-2026-08-05.md) | The current experiment: data, frame calibration, running it, reading the results. |
| [Ongoing work](docs/ON-GOING-WORK.md) | The author's to-do list. |

## Status

Proof of concept. The pipeline runs real experiments end to end, but there are rough edges; see [known limitations](docs/ARCHITECTURE.md#known-limitations).

`requirements.txt` is unpinned and Rerun's Python API changes often, so if something breaks after a fresh install, compare against the versions this was last tested with: Python 3.14.6, rerun-sdk 0.46.1, numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, networkx 3.7, fpdf2 2.9.0 and PyYAML 6.0.5.
