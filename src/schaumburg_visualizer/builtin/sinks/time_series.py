from src.schaumburg_visualizer.messages.protocol_data import Series
from typing import override, Any
from ...core import Broker, Node
from ...core.registry import register_node
from .base import View

import rerun as rr
import rerun.blueprint as rrb
import numpy as np

# ToDo: Add some more configuration options for a series, for PoC it is fine to just have the input_topic
# In the future it might be nice to change color
@register_node("visual", "time_series")
class TimeSeries(Node, View):
    def __init__(self, entity_path : str, broker : Broker, cfg : dict):
        super().__init__(entity_path, broker)

        self.input_topic = cfg["input_topic"]
        self.sub = self.declare_subscription(self.input_topic)

    @override
    def handle_message(self, message : Series):
        rr.set_time(
                "time",
                timestamp=np.datetime64(message.get_time_ns(), "ns"),
                )

        for field_name, component in message.serialize().items():
            rr.log(f"{self.entity_path}/{field_name}", rr.Scalars(component))

    
    # View Contract
    def blueprint(self) -> rrb.View:
        return rrb.TimeSeriesView(
                name=self.entity_path,
                origin=self.entity_path
                )


