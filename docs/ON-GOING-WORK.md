# Ongoing work

What's planned next for the visualizer.

## Calibration node

The IMU's heading offset is currently a hand-tuned rotation in `config.yaml` (the `/robot/imu_sensor_to_world_pre_pre` transform), and recomputing it means running a [separate script](experiments/imu-vs-optitrack-2026-08-05.md#recomputing-the-heading-offset). The offset is different for every experiment, so it shouldn't depend on hand-tuning or a one-off script.

A calibration node would work out the heading offset from the data itself, then reroute its subscriptions and publications so the corrected stream feeds the rest of the pipeline, with no separate script to run.

Things to settle:

- **Rewiring at runtime.** `Publisher.unpublish()` and `Subscription.unsubscribe()` already exist, so a node can change its wiring while data flows. The broker's startup checks and the `-g` graph only see the wiring from before calibration, though.
- **Messages before calibration.** The offset isn't known until enough data has arrived (the stationary start of the take). Messages that arrive before then can be held back and released once the offset is known, dropped, or passed through uncorrected. Held messages also need a way out at the end of the stream if calibration never completes, for example a `close()` method like `approx_time_sync`'s.
- **Input.** Like `rmse`, it needs the two orientation streams paired in time, so it would likely subscribe to an `approx_time_sync` output.

## Clean up the video implementation

The video node was made towards the end of my internship, and while it works I did notice it had some weird artifacts when the video wasn't in sync with the other nodes.

## A comprehensive built-in node library

The built-ins cover CSV files, positions and orientations, frame transforms, approximate time sync, cubes, time series and two orientation reports (see the [node catalog](nodes/README.md)). Candidates for what to add next:

- the `scalar` loader and `time_offset` filter, which already exist as worked examples in [building-nodes.md](building-nodes.md);
- `csv_out`, which is already sketched (commented out) in the `reports` section of `config.yaml`;
- loaders for the IMU's other columns (`gravity_*`, `linear_*`);
- a filter that drops samples flagged as invalid, such as OptiTrack's `tracking_valid`;
- visuals for the Rerun view types beyond 3D views and time series.

## Live sources

Sources currently replay files as fast as the pipeline can process them, and the run ends when every source returns. A live source, such as a socket reader, changes some of those assumptions:

- **I/O.** It would await real I/O instead of `asyncio.sleep(0)`, which fits the existing asyncio model.
- **Ending the run.** A live source may never return, so flushing buffered data and writing the report need another trigger, such as Ctrl+C or a time limit.
- **Back-pressure.** Processing is synchronous, so a slow node delays reading from the source. Some buffering or dropping policy may be needed.
- **Timestamps.** Decide between the sensor's own clock and arrival time.
- **Unreliable links.** Disconnects and lag need handling.
