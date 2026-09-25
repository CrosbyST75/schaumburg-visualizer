from src.schaumburg_visualizer.core.registry import register_node
from src.schaumburg_visualizer.messages.spatial import Position, Orientation
from typing import override
from src.schaumburg_visualizer.core import Broker, Node

from .base import View

import rerun as rr
import rerun.blueprint as rrb

import numpy as np


@register_node("visual", "spatial_view")
class Spatial_View(Node, View):
    def __init__(self, entity_path : str, broker : Broker, cfg : dict):
        super().__init__(entity_path, broker)
        self.cfg = Spatial_View_Config(cfg)

        self.declare_subscription(self.cfg.input_topic)

        rr.log(
                self.entity_path,
                rr.Boxes3D(half_sizes=self.cfg.size,
                           colors=self.cfg.color,
                           fill_mode=self.cfg.fill),
                rr.TransformAxes3D(0.5),
                static=True
                )

    @override
    def handle_message(self, message):
        self.update_view(*message)


    def blueprint(self) -> rrb.View:
        return rrb.Spatial3DView(
            name=self.entity_path,
        )

    def update_view(self, pos : Position, rot : Orientation):
        rr.set_time(
                "time",
                timestamp=np.datetime64(pos.timestamp_ns, "ns"),
                )
        rr.log(
                self.entity_path,
                rr.Transform3D(
                    translation=[pos.x, pos.y, pos.z],
                    rotation=rr.Quaternion(xyzw=[rot.x, rot.y, rot.z, rot.w])
                    )
                )

class Spatial_View_Config:
    def __init__(self, cfg : dict):
        self.input_topic : str = cfg["input_topic"]
        self.color = cfg.get("color", [255, 0, 0])
        self.size = cfg.get("size", [0.2, 0.2, 0.2])
        mode = cfg.get("fill", "Solid")
        self.fill = self._create_fill(mode)

    def _create_fill(self, mode : str) -> rr.components.FillMode:
        match mode:
            case "Solid" : return rr.components.FillMode.Solid
            case "Transparent" : return rr.components.FillMode.TransparentFillMajorWireframe
            case "Wireframe" : return rr.components.FillMode.MajorWireframe
            case _: raise ValueError(f"ERROR: No mathcing fill mode {mode}")

