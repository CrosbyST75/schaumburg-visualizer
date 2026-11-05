# Approach will be to collect all samples and compare at the end

from pathlib import Path
from typing import override

import numpy as np

from src.schaumburg_visualizer.core import Broker, Node
from src.schaumburg_visualizer.core.registry import register_node
from src.schaumburg_visualizer.messages.spatial import Orientation

from .base import Report


@register_node("report", "rmse")
class RMSE(Node, Report):
    def __init__(self, entity_path: str, broker: Broker, cfg: dict):
        super().__init__(entity_path, broker)

        self.synced_sample = cfg["sync_node"]

        self.declare_subscription(self.synced_sample)
        self.running_sse = 0
        self.count = 0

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

    def render_report(self, filepath: Path):
        # Now we will write out the RMSE error
        if self.count == 0:
            out = 0.0

        rmse_rad = np.sqrt(self.running_sse / self.count)
        out = np.degrees(rmse_rad)

        # The writing sections
        with open(filepath, "a") as file:
            file.write(f"========================\n")
            file.write(f"RMSE : {out:.2f} degrees\n")
            file.write(f"========================\n")
