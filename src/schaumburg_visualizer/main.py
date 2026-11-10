import argparse
import asyncio
from pathlib import Path

import numpy as np
import rerun as rr
import rerun.blueprint as rrb

from src.schaumburg_visualizer.builtin.sinks.base import View
from src.schaumburg_visualizer.utils.fpdf_wrapper import FpdfBuilder

from .builder import load_pipeline
from .builtin.reports.base import Report
from .builtin.sources.base import DataSource
from .core.broker import Broker
from .graph_render import render_dependency_graph


async def run_sources(sources: list[DataSource]):
    await asyncio.gather(*(source.start() for source in sources))


def parse_args():
    parser = argparse.ArgumentParser(
        description="Starts up a robotics visualizer based on a config file."
    )
    parser.add_argument("config_file", help="Config file to build visual DAG")
    parser.add_argument(
        "-g", help="generates a graph of the pipeline.", action="store_true"
    )
    return parser.parse_args()


if __name__ == "__main__":
    rr.init("demo", spawn=True)
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
    broker = Broker()

    args = parse_args()

    nodes, layout = load_pipeline(args.config_file, broker)
    if layout is None:
        raise RuntimeError("Layout cannot be None")

    warnings = broker.validate()
    for w in warnings:
        print(f"WARNING: {w}")

    if args.g:
        graph = broker.build_dependancy_graph()
        path = render_dependency_graph(graph, output_path="pipeline_graph.svg")
        print(f"Wrote dependency graph to {path}")

    sources = [n for n in nodes if isinstance(n, DataSource)]
    # visuals = [n for n in nodes if isinstance(n, View)]
    reports = [n for n in nodes if isinstance(n, Report)]

    # views = [v.blueprint() for v in visuals]
    # blueprint = rrb.Blueprint(rrb.Grid(*views))
    rr.send_blueprint(layout)

    asyncio.run(
        run_sources(sources)
    )  # Ignore error the list comprehension ensures it is datasource protocols

    # Construct report
    doc = FpdfBuilder(
        "HSB Humanoid Validation Report",
        "Generated from the Schaumburg Visualizer Program",
    )

    for r in reports:
        r.render_section(doc)
    doc.save(Path("report.pdf"))

    # test = Path("Test.txt")
    # with open(test, "w") as file:...
    # for r in reports:
    #     r.render_report(test)
