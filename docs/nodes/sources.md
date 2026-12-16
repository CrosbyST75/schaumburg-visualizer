# Sources

Sources are where data enters the pipeline. A source reads records from somewhere (today, a CSV file) and publishes each one as a `RawEntry` on the topic given by its `name`. Sources never subscribe to anything.

## How sources run

Once the pipeline is built, `main.py` starts every source at the same time with `asyncio.gather`. Each source publishes one row and then yields (`await asyncio.sleep(0)`) so the next source can publish one. Rows from different files are therefore interleaved one for one, **not** merged in timestamp order. Nodes that care about time, such as `approx_time_sync`, are written to cope with that.

Each `publish()` runs the entire downstream chain before it returns (see the [execution model](../ARCHITECTURE.md#execution-model)). When the last source finishes, the run is over and the reports are written. Files are replayed as fast as the pipeline can process them, not in real time; scrub Rerun's `time` timeline to replay them at your own pace.

## `csv`

`CSVDataSource` in `builtin/sources/csv_source.py`

Reads a CSV file that has a header row and publishes one `RawEntry` per data row.

| Key | Type | Default | Description |
|---|---|---|---|
| `filepath` | string | required | Path to the CSV file, relative to the directory you run from (not to the config file). |
| `time.keys` | list of strings | required | The column or columns that hold the timestamp, in the order the parser expects. |
| `time.type` | string | required | The timestamp parser: `epoch_ns`, `ns` or `iso` (see below). |

It publishes `RawEntry(source=<name>, timestamp_ns=<parsed time>, fields=<the whole row>)` on `name`. `fields` contains every column of the row as a **string**; loaders pick out the columns they need and convert them. The source prints `Opening <name>` when it starts.

```yaml
sources:
  - type: csv
    name: /imu/raw_entry
    config:
      filepath: "./data/ism6hg256x_2026-08-05_15-34-38.csv"
      time: { keys: ["timestamp_s", "timestamp_ns"], type: ns }
```

### Timestamp parsers

Everything downstream works in integer nanoseconds since the Unix epoch. `time.type` decides how the `time.keys` columns are converted to that:

| `type` | Columns | Conversion | Example from `data/` |
|---|---|---|---|
| `epoch_ns` | one: integer nanoseconds since the epoch | `int(value)` | `point_a_windows_time_ns` = `1785962078612862300` |
| `ns` | two: whole seconds, then the nanosecond part | `int(seconds) * 10**9 + int(nanoseconds)` | `timestamp_s`, `timestamp_ns` = `1785962078`, `604545846` |
| `iso` | one: an ISO 8601 date and time | `datetime.fromisoformat(value).timestamp()`, in nanoseconds | `point_a_windows_time_iso` = `2026-08-05 15:34:38.612862` |

The parsers live in `timeparsers/timeparsers.py`, and `create_timestamp_parser()` in `timeparsers/timefactory.py` maps the names to classes.

### Things to know

- `ns` means *seconds plus nanoseconds*, in two columns. A single column of nanoseconds is `epoch_ns`.
- `epoch_ns` and `ns` need integer text. Values such as `1.7859e18` or `1785962078.6` fail with a `ValueError`.
- `iso` interprets a timestamp with no UTC offset as local time on the machine running the visualizer, and it goes through a float, so precision below a microsecond is lost. The IMU log's `hsb_time` column (`2026-08-05 03:34:38.604546 PM CDT`) is not ISO 8601 and can't be used with `iso`.
- A `time.keys` column that isn't in the file is skipped silently, and the parser then fails on the first row with an `IndexError`. If you see one, check the column names.
- Every row is published. There is no filtering, for example on OptiTrack's `tracking_valid` column.

## Adding a source

A new source implements `async def start(self)`, publishes `RawEntry` messages, and yields between them. See [Building nodes: sources](../building-nodes.md#sources).
