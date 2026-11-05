# Creating a Visualization Pipeline

To start creating your own custom visualization pipeline there are 4 sections that define the lifecycle of your data from ingestion, serialization, processing and displaying. The following sections go over how to define this for your data and are separated as such:
```
sources:
loaders:
filters:
visuals:
```

## Sources
The first thing is to define how and where to extract data from. There are numerous different sources for data that the pipeline can support, and their documentation can be found in `./docs/nodes/sinks/`, but we'll be focusing on CSV data loading for this example.

The `sources` section expects entries to follow this general structure: type, name, and config. The type represents how the data is being read, for csvs you would write csv. The name tells the source where to publish its data on a new sample, the system follows a `/` pattern for its pathing. Finally, the config is for source specific configurations, for example, a csv data source needs to know where the file is and where to look for the times.

```yaml
- type: csv
  name: /optitrack/raw_entry
  config:
    filepath: "./data/OrinSync_Take 2026-08-05 03.34.38 PM.csv"
    time: { keys: ["point_a_windows_time_ns"], type: epoch_ns}

```

That defines the general structure for source nodes. However, source nodes publish the pipeline's RawEntry messages which are dicts of the values they read, we need to connect them to loaders to serialize the data for the rest of the pipeline.

## Loaders
