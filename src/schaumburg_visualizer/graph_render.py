"""
Renders the broker's pub/sub dependency graph using networkx + matplotlib.

Install requirements:
    pip install networkx matplotlib
"""

import networkx as nx
import matplotlib.pyplot as plt


def _layered_layout(g: "nx.DiGraph") -> dict:
    """Left-to-right layered layout based on topological generation.

    Falls back to spring_layout if the graph has a cycle (the docstring on
    build_dependancy_graph warns it doesn't validate for acyclicity, so a
    misconfigured pipeline could produce one).
    """
    try:
        generations = list(nx.topological_generations(g))
    except nx.NetworkXUnfeasible:
        return nx.spring_layout(g, seed=0)

    pos = {}
    for x, layer in enumerate(generations):
        layer = sorted(layer)
        for y, node in enumerate(layer):
            # Center each layer vertically around 0.
            pos[node] = (x, y - (len(layer) - 1) / 2)
    return pos


def render_dependency_graph(
    graph: dict[str, set[str]],
    output_path: str = "pipeline_graph.svg",
    figsize: tuple[float, float] = (10, 6),
) -> str:
    """Renders a pub/sub dependency graph built by Broker.build_dependancy_graph.

    Args:
        graph: mapping of publisher entity_path -> set of subscriber entity_paths.
        output_path: file to save to; extension controls the format
            (.svg, .png, .pdf, etc. — anything matplotlib's savefig supports).
        figsize: figure size in inches.

    Returns:
        Path to the rendered file.
    """
    g = nx.DiGraph()
    # Every publisher and every subscriber needs a node, even if a node only
    # ever appears as a subscriber (e.g. a terminal View with no outputs).
    all_nodes = set(graph.keys()) | {sub for subs in graph.values() for sub in subs}
    g.add_nodes_from(all_nodes)
    for publisher, subscribers in graph.items():
        for subscriber in subscribers:
            g.add_edge(publisher, subscriber)

    pos = _layered_layout(g)

    fig, ax = plt.subplots(figsize=figsize)
    nx.draw_networkx_nodes(g, pos, ax=ax, node_shape="s", node_size=2200,
                            node_color="#eef2ff", edgecolors="#555555")
    nx.draw_networkx_labels(g, pos, ax=ax, font_size=9, font_family="sans-serif")
    nx.draw_networkx_edges(g, pos, ax=ax, edge_color="#555555", arrowsize=15,
                            connectionstyle="arc3,rad=0.05")

    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)
    return output_path
