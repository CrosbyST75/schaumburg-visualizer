# Reports

Report nodes collect data while the pipeline runs and add a section to a PDF once every source has finished. `main.py` creates one document titled "HSB Humanoid Validation Report", calls `render_section(doc)` on each report node in config order, and saves the result as `report.pdf` in the current directory. Report nodes can also publish, as `lag_estimation` does, so their results can be plotted while the data streams.

## `rmse`

`RMSE` in `builtin/reports/rmse_error.py`

The angular error between two orientation streams.

| Key | Type | Default | Description |
|---|---|---|---|
| `sync_node` | string | required | The **`output_topic`** of an `approx_time_sync` that pairs the two orientation streams. Despite the key's name, this is a topic, not the sync's `name`. |

Consumes `(Orientation, Orientation)` tuples, read as `(ground truth, sensor)`. Publishes nothing.

For each pair it computes the shortest-path angle between the two orientations,

```
θ = 2 · arccos(|q_gt · q_sensor|)
```

and keeps every θ. The absolute value makes q and −q, which are the same rotation, give an error of zero. The report section contains:

- a heading, "Orientation RMSE: <name>", and a sentence giving the number of samples and the overall RMSE, `sqrt(mean(θ²))`, in degrees;
- a figure of θ for every sample, with a histogram beside it;
- a table of the RMSE, mean, median, 95th percentile and maximum, in degrees.

```yaml
filters:
  - type: approx_time_sync
    name: /robot/orientation_error
    config:
      input_topics: [/robot/imu_sensor_to_world, /robot/orientation_sensor_to_world]
      output_topic: /robot/orientation_errors

reports:
  - type: rmse
    name: /report/rmse
    config:
      sync_node: /robot/orientation_errors
```

Things to know:

- The metric is symmetric, so the order of the tuple doesn't change the numbers. (The bundled config actually passes `(IMU, OptiTrack)`.)
- Both streams must already be in the same world frame and body frame, or the error measures the frame mismatch rather than the sensor.
- Quaternions aren't normalised first, so non-unit input gives a wrong angle.
- The figure's x-axis is the sample index, not time.
- If no pairs arrive (for example because `sync_node` is misspelled, which also prints a broker warning at startup), `render_section` crashes with an `IndexError` and no PDF is written at all.

## `lag_estimation`

`LagEstimator` in `builtin/reports/orientation_lag.py`

Estimates the time offset between two orientation streams by cross-correlating their angular velocities over a sliding window.

| Key | Type | Default | Description |
|---|---|---|---|
| `input_topic` | string | required | The `output_topic` of an `approx_time_sync` that pairs the two streams as `(A, B)`. |
| `window_s` | number | `10.0` | Length of data each estimate uses, in seconds. |
| `hop_s` | number | `1.0` | Time between estimates, in seconds of data time. |
| `max_lag_ms` | number | `200.0` | The largest lag searched for, in either direction. |
| `grid_ms` | number | `1.0` | Resampling step for the correlation. |
| `min_motion` | number | `0.1` | Minimum mean angular rate of stream A in the window, in rad/s, for an estimate to be accepted. |
| `min_corr` | number | `0.5` | Minimum peak correlation (0 to 1) for an estimate to be accepted. |
| `history` | integer | `1000` | How many accepted estimates to keep. |

Consumes `(Orientation, Orientation)` tuples. For every accepted estimate it publishes `Point(data=lag_ms, data_name="lag_ms", timestamp_ns=<end of the window>)` on `name`, so a `time_series` subscribed to `name` plots the lag over time.

How it works:

1. It keeps roughly the last `window_s` of samples from each stream, separately, skipping any sample whose timestamp isn't newer than the previous one.
2. Once a full window has arrived, and every `hop_s` after that, it computes each stream's angular velocity (in the body frame) from consecutive quaternions, resamples both onto a common grid with a `grid_ms` step, and computes the normalised cross-correlation of each axis with an FFT, for lags up to `max_lag_ms` either way.
3. It combines the three axes, finds the correlation peak, and fits a parabola through the peak and its neighbours to get a lag finer than the grid.
4. It rejects the estimate if there's too little motion, if the correlation is weak, or if the peak sits at the edge of the search range.

**Sign:** a positive `lag_ms` means stream **B, the second element of the tuple, sees a motion later than A**. The comment in the code ("positive = ISM later than Orin") only holds when the sync lists OptiTrack first. The bundled config lists the IMU first, so with it a positive lag means OptiTrack is later.

```yaml
reports:
  - type: lag_estimation
    name: /report/lag
    config:
      input_topic: /robot/orientation_errors
      window_s: 10
      hop_s: 1

visuals:
  nodes:
    - type: time_series
      name: /report/lag_ms
      config:
        input_topic: /report/lag
```

Things to know:

- **It doesn't write a PDF section yet.** `render_report()` is an empty stub and `render_section()` is the protocol's do-nothing default, so the results only appear on its published topic.
- The key is `hop_s`. The commented-out example in `config.yaml` uses `hops_s`, which is silently ignored (the default happens to be the same value).
- The two streams' body frames must be aligned for the per-axis correlation to mean anything. Their world frames don't matter.
- Its buffers are sized for at most 130 Hz per stream (`window_s × 130 × 1.5` samples). A faster stream shortens the effective window.
- Estimates are spaced by timestamps (data time), not by wall-clock time.
- `min_motion` is only checked against stream A.

## The report builder

`render_section` receives a `ReportBuilder` (the protocol in `builtin/reports/base.py`). The implementation `main.py` passes is `FpdfBuilder` from `utils/fpdf_wrapper.py`:

| Method | What it does |
|---|---|
| `heading(text, level=1)` | A section heading, level 1 to 3, with an entry in the PDF outline. Starts a new page if there isn't room for some content below it. |
| `paragraph(text, markdown=False)` | Body text. `markdown=True` enables `**bold**` and `__italic__`. |
| `figure(fig, caption="", width=None, dpi=150, close=True)` | Embeds a Matplotlib figure as a centred PNG, numbered "Figure N" if it has a caption, and closes the figure. The protocol only declares `fig` and `caption`. |
| `table(rows, header=None, caption="", col_widths=None)` | A table with an optional bold header row that repeats across page breaks. Floats are formatted with `{:.4g}`. Numbered "Table N" if it has a caption. |
| `page_break()` | Starts a new page. |
| `save(filepath)` | Writes the PDF. Called by `main.py`; report nodes shouldn't call it. |

Every page has a header (the report title on the left, and "Generated from the Schaumburg Visualizer Program" with the date and time on the right) and a "Page N/M" footer. The built-in Helvetica font only covers Latin-1: a degree sign works, but Greek letters such as θ or ω raise an `FPDFUnicodeEncodingException`, unless TTF fonts are passed to `FpdfBuilder`, which `main.py` doesn't do.

## Adding a report

See [Building nodes: reports](../building-nodes.md#reports).
