from src.schaumburg_visualizer.builtin.sinks.base import View
import asyncio
import rerun as rr
import rerun.blueprint as rrb
import numpy as np

from .builder import load_pipeline
from .core.broker import Broker
from .builtin.sources.base import DataSource

async def run_sources(sources : list[DataSource]):
    await asyncio.gather(*(source.start() for source in sources))

if __name__ == "__main__":

    rr.init("demo", spawn=True)
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
    broker = Broker()
    # Add this to a CLI soon
    nodes = load_pipeline("./config.yaml", broker)

    warnings = broker.validate()
    for w in warnings:
        print(f"WARNING: {w}")

    sources = [n for n in nodes if isinstance(n, DataSource)]
    visuals = [n for n in nodes if isinstance(n, View)]

    views = [v.blueprint() for v in visuals]
    blueprint = rrb.Blueprint(rrb.Grid(*views))
    rr.send_blueprint(blueprint)

    asyncio.run(run_sources(sources)) # Ignore error the list comprehension ensures it is datasource protocols
