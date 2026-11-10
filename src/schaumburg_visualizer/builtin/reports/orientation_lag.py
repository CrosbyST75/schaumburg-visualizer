# This node finds the average lag between the systems, by using large changes in agular rates on an axis to align when a movement happened and aligning them up by time
# The lag is then the timestamp differenece between when sensorA saw a movement vs sensorB saw a movement
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, override

import numpy as np
from scipy.spatial.transform import Rotation as Rot

from src.schaumburg_visualizer.core.registry import register_node
from src.schaumburg_visualizer.messages.raw import Timestamp
from src.schaumburg_visualizer.messages.spatial import Orientation, Point

from ...core import Broker, Node
from .base import Report, ReportBuilder


@register_node("report", "lag_estimation")
class LagEstimator(Node, Report):
    def __init__(self, entity_path: str, broker: Broker, cfg: dict):
        super().__init__(entity_path, broker)
        self.cfg: LagEstimatorConfig = LagEstimatorConfig(cfg)

        self.pub = self.declare_publisher(f"{self.entity_path}")
        self.declare_subscription(self.cfg.input_topic)

        # 130 hz upper bound per stream
        maxlen = int(self.cfg.window_s * 130 * 1.5)
        self._sensorA_t, self._sensorA_q = deque(maxlen=maxlen), deque(maxlen=maxlen)
        self._sensorB_t, self._sensorB_q = deque(maxlen=maxlen), deque(maxlen=maxlen)

        self._next_estimate_ns: Optional[int] = None
        self.estimates: deque[LagEstimate] = deque(maxlen=self.cfg.history)

    @override
    def handle_message(self, message):
        self._on_pair(*message)

    def render_report(self, builder: ReportBuilder):...
        # with open(filepath, "a") as file:
        #     accepted = [e.lag_ms for e in self.estimates if e.accepted]
        #     if not accepted:
        #         file.write("Lag: no accepted estimates\n")
        #         return
        #
        #     mean = np.mean(accepted)
        #     median = np.median(accepted)
        #
        #     file.write(f"========================\n")
        #     file.write(f"Mean Lag: {mean:.2f} ms\n")
        #     file.write(f"Median Lag: {median:.2f} ms\n")
        #     file.write(f"========================\n")

    def _on_pair(self, sensorA: Orientation, sensorB: Orientation):
        self._append_unique(self._sensorA_t, self._sensorA_q, sensorA)
        self._append_unique(self._sensorB_t, self._sensorB_q, sensorB)

        newest = max(self._sensorA_t[-1], self._sensorB_t[-1])
        if self._next_estimate_ns is None:
            # first estimate once a full window has been collected
            self._next_estimate_ns = newest + int(self.cfg.window_s * 1e9)
        if newest >= self._next_estimate_ns:
            self._next_estimate_ns = newest + int(self.cfg.hop_s * 1e9)
            self.estimate_now()

    def estimate_now(self):
        """Estimate lag on current buffer, called every hop_s."""
        est = self._estimate_window(
            np.array(self._sensorA_t, dtype=np.int64),
            np.array(self._sensorA_q),
            np.array(self._sensorB_t, dtype=np.int64),
            np.array(self._sensorB_q),
        )

        if est is not None and est.accepted == True:
            self.estimates.append(est)
            self.pub.publish(Point(est.lag_ms, "lag_ms", est.window_end_ns))
        return est

    def _append_unique(
        self,
        timestamp_list: deque,
        quat_sample_list: deque,
        orientation_sample: Orientation,
    ) -> None:
        """This node does not know how the samples are syncd, so we cannot assume that the samples that come in don't hae the same timestamp.
        A stream only moves up, so we just check that the last sample is not the same time"""

        timestamp_ns = orientation_sample.timestamp_ns
        # If we have a list of samples, and this new sample is = or less than the most recent sample, ignore
        if timestamp_list and timestamp_ns <= timestamp_list[-1]:
            return
        timestamp_list.append(timestamp_ns)
        quat_sample_list.append(orientation_sample.as_quat())

    def _estimate_window(
        self,
        a_timestamp_list: np.ndarray,
        a_orientation_list: np.ndarray,
        b_timestamp_list: np.ndarray,
        b_orientation_list: np.ndarray,
    ) -> Optional[LagEstimate]:

        if len(b_timestamp_list) < 10 or len(a_timestamp_list) < 10:
            return None

        t0 = min(a_timestamp_list[0], b_timestamp_list[0])
        ta, wa = self._angular_vel(a_timestamp_list - t0, a_orientation_list)
        tb, wb = self._angular_vel(b_timestamp_list - t0, b_orientation_list)

        end = min(ta[-1], tb[-1])
        start = max(ta[0], tb[0], end - self.cfg.window_s * 1e9)
        grid = np.arange(start, end, self.cfg.grid_ms * 1e6)
        max_lag = int(self.cfg.max_lag_ms / self.cfg.grid_ms)

        if len(grid) < 4 * max_lag:
            return None

        wa_g = np.column_stack([np.interp(grid, ta, wa[:, k]) for k in range(3)])
        wb_g = np.column_stack([np.interp(grid, tb, wb[:, k]) for k in range(3)])

        motion = float(np.linalg.norm(wa_g, axis=1).mean())

        lags, per_axis = self._xcorr_terms(wa_g, wb_g, max_lag)
        lag_ms, corr = self._refinde_peaks(
            lags, self._combine(per_axis), self.cfg.grid_ms
        )
        axis = tuple(
            self._refinde_peaks(lags, self._combine(per_axis, k), self.cfg.grid_ms)[0]
            for k in range(3)
        )

        reason = ""
        if motion < self.cfg.min_motion:
            reason = "too little motion"
        elif corr < self.cfg.min_corr:
            reason = "weak correlation"
        elif abs(lag_ms) >= self.cfg.max_lag_ms - self.cfg.grid_ms:
            reason = "peak at edge of search range"
        return LagEstimate(
            window_end_ns=int(end + t0),
            lag_ms=lag_ms,
            corr=corr,
            axis_lags_ms=axis,
            motion=motion,
            accepted=not reason,
            reason=reason,
        )

    def _angular_vel(self, timestamp_ns, orientation_list):
        r = Rot.from_quat(orientation_list)
        rel = r[:-1].inv() * r[1:]
        dt = np.diff(timestamp_ns) / 1e9
        return (timestamp_ns[:-1] + timestamp_ns[1:]) / 2, rel.as_rotvec() / dt[:, None]

    def _xcorr_terms(self, a, b, max_lag):
        """Per-axis pieces of the correlation of a(t) with b(t + lag), via FFT.

        Returns lags and a tuple (cross, energy_a, energy_b), each of shape (n_lags, 3),
        where energy_* are the sums of squares over the overlapping part at each lag.
        """
        n = len(a)
        a = a - a.mean(axis=0)
        b = b - b.mean(axis=0)

        nfft = 1 << int(np.ceil(np.log2(2 * n)))
        c = np.fft.irfft(
            np.conj(np.fft.rfft(a, nfft, axis=0)) * np.fft.rfft(b, nfft, axis=0),
            nfft,
            axis=0,
        )

        lags = np.arange(-max_lag, max_lag + 1)
        cross = c[lags % nfft]

        ca = np.vstack([np.zeros(3), np.cumsum(a**2, axis=0)])  # ca[k] = sum of a[:k]^2
        cb = np.vstack([np.zeros(3), np.cumsum(b**2, axis=0)])
        pos = lags >= 0
        ea = np.where(pos[:, None], ca[n - np.abs(lags)], ca[n] - ca[np.abs(lags)])
        eb = np.where(pos[:, None], cb[n] - cb[np.abs(lags)], cb[n - np.abs(lags)])
        return lags, (cross, ea, eb)

    def _combine(self, terms, axis=None):
        """Normalised correlation: all axes as one vector, or a single axis."""
        cross, ea, eb = terms
        if axis is None:
            num, da, db = cross.sum(1), ea.sum(1), eb.sum(1)
        else:
            num, da, db = cross[:, axis], ea[:, axis], eb[:, axis]
        denom = np.sqrt(da * db)
        return np.divide(num, denom, out=np.zeros_like(num), where=denom > 0)

    def _refinde_peaks(self, lags, scores, grid_ms):
        """Fit a parabola through the peak and its neighbours for sub-millisecond lag."""
        k = int(np.argmax(scores))
        offset = 0.0
        if 0 < k < len(scores) - 1:
            y0, y1, y2 = scores[k - 1 : k + 2]
            d = y0 - 2 * y1 + y2
            if d != 0:
                offset = 0.5 * (y0 - y2) / d
        return (lags[k] + offset) * grid_ms, float(scores[k])


class LagEstimatorConfig:
    def __init__(self, cfg: dict):
        self.input_topic: str = cfg["input_topic"]
        self.window_s: float = cfg.get("window_s", 10.0)
        self.hop_s: float = cfg.get("hop_s", 1.0)
        self.max_lag_ms: float = cfg.get("max_lag_ms", 200.0)
        self.grid_ms: float = cfg.get("grid_ms", 1.0)
        self.min_motion: float = cfg.get("min_motion", 0.1)
        self.min_corr: float = cfg.get("min_corr", 0.5)
        self.history: int = cfg.get("history", 1000)


@dataclass(frozen=True)
class LagEstimate:
    window_end_ns: int  # timestamp of the newest sample in the window
    lag_ms: float  # positive = ISM later than Orin
    corr: float  # vector correlation at the peak (0..1)
    axis_lags_ms: tuple  # (x, y, z) lags, for checking frame alignment
    motion: float  # mean angular rate in the window, rad/s
    accepted: bool  # passed the motion and correlation gates
    reason: str = ""  # why it was rejected, if it was
