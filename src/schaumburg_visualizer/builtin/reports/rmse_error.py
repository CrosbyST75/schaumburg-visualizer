# Approach will be to collect all samples and compare at the end

from pathlib import Path
from typing import override

import matplotlib.pyplot as plt
import numpy as np

from src.schaumburg_visualizer.core import Broker, Node
from src.schaumburg_visualizer.core.registry import register_node
from src.schaumburg_visualizer.messages.spatial import Orientation

from .base import Report, ReportBuilder


@register_node("report", "rmse")
class RMSE(Node, Report):
    def __init__(self, entity_path: str, broker: Broker, cfg: dict):
        super().__init__(entity_path, broker)

        self.synced_sample = cfg["sync_node"]

        self.declare_subscription(self.synced_sample)
        self.running_sse = 0
        self.count = 0
        self.errors_deg: list[float] = []

    @override
    def handle_message(self, message):
        self.update_running_averages(*message)

    def update_running_averages(self, gt: Orientation, sensor: Orientation):
        # 1. Compute the absolute dot product (inner product)
        # Quaternions must be unit length for this to represent cos(theta/2)
        dot_product = np.abs(np.dot(gt.as_quat(), sensor.as_quat()))

        # 2. Clip the dot product to handle floating-point precision edge cases
        dot_product = np.clip(dot_product, -1.0, 1.0)

        # 3. Calculate the shortest-path angular error
        error_rad = 2.0 * np.arccos(dot_product)

        self.running_sse += error_rad**2
        self.count += 1
        self.errors_deg.append((float(np.degrees(error_rad))))

    @property
    def rmse_deg(self) -> float:
        if self.count == 0:
            return 0.0
        return float(np.degrees(np.sqrt(self.running_sse / self.count)))

    @override
    def render_section(self, doc: ReportBuilder):
        doc.heading(f"Orientation RMSE: {self.entity_path}")
        # Now we will write out the RMSE error
        if self.count == 0:
            doc.paragraph(f"No samples were received from '{self.synced_sample}'.")

        err = np.asarray(self.errors_deg)
        doc.paragraph(
            f"Shortest-path angular error between ground truth and sensor"
            f"orienation, computed over {self.count} synchronized samples"
            f"from '{self.synced_sample}'. Overall RMSE is "
            f"**{self.rmse_deg:.2f} degrees**.",
            markdown=True,
        )
        fig, (ax_t, ax_h) = plt.subplots(
            1, 2, figsize=(8, 3), gridspec_kw={"width_ratios": [2.5, 1]}
        )
        ax_t.plot(err, lw=0.6)
        ax_t.axhline(self.rmse_deg, color="tab:red", ls="--", lw=1, label="RMSE")
        ax_t.set_xlabel("Sample")
        ax_t.set_ylabel("Angular error (deg)")
        ax_t.legend(loc="upper right")
        ax_h.hist(err, bins=40, orientation="horizontal")
        ax_h.set_xlabel("Count")
        ax_h.sharey(ax_t)
        ax_h.tick_params(labelleft=False)
        fig.tight_layout()
        doc.figure(fig, caption="Angular error over the stream and its distribution")

        doc.table(
            [
                ("RMSE", f"{self.rmse_deg:.2f}"),
                ("Mean", f"{err.mean():.2f}"),
                ("Median", f"{np.median(err):.2f}"),
                ("95th percentile", f"{np.percentile(err, 95):.2f}"),
                ("Max", f"{err.max():.2f}"),
            ],
            header=("Metric", "Error (deg)"),
            caption=f"Angular error statistics ({self.count} samples)",
            col_widths=(2, 1),
        )
