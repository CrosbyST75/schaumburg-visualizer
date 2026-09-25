# Schaumburg Visualizer
<img width="877" height="1346" alt="image" src="https://github.com/user-attachments/assets/d65cd5a5-6eee-4646-b7e4-6f7c38eda63c" />

Robotics often requires working with multi-modal data representing different types, timestamps, and frames of reference. While making a visualization for a single type of robot is not a difficult problem, but when the type and
shape of incoming data changes frequently, a one-off visualization script becomes a bottleneck. The Schaumburg Visualizer is an approach to solving this issue. The program takes a declarative yaml file and constructs a complex render pipeline from it.

This pipeline encapsulates the full life cycle for the data allowing for fine control on where the data is coming from, how that data is serialized, how to process the data (time syncing, frame transformations, etc), and how to display it.

## Highlights
- **Swap logs with a single line edit** : point a source at a new file
  and the rest of the pipeline (loaders, filters, visuals) keeps working.
- **Add new sensors or sensor outputs in a few lines** : no code changes,
  just a new `source`/`loader` entry in the config.
- **Render to different viewers quickly** : the same processed data can
  feed multiple visuals without rewiring anything upstream.

## Requirements
Python >= 3.14.7

## Usage
Start by entering a virtual environment and installing the package's dependencies.
```
python3 -m venv .venv

source .venv/bin/activate

pip install -r requirements.txt
```

Then to startup the pipeline run the following command.
```bash
python3 -m src.schaumburg.main <CONFIG_FILEPATH>
```
This will read your config file, and construct the nodes accordingly. For debugging it may be helpful to add the `-g` flag which generates a graph of the connections between publishers and subscribers.


## How it Works
Under the hood the architecture uses a pub/sub model, which moves messages along four types of nodes:

| Stage  | Role |
|--------|------|
| Source | Raw data (csv, live topic, etc) |
| Loader | Reads a source and serializes fields into typed data (position, orientation, velocity, etc) |
| Filter | Transforms, delays or combines data (frame transforms, time sync, etc.) |
| Visual | Renders the final data into a [rerun](https://rerun.io) viewport |

Nodes connect by topic name, a `name` publishes, an `input_topic` subscribes, so you can build arbitrary graphs, such as syncing two independently transformed sensor streams into a single robot pose.
