# graph.py
"""Build and visualize the internal link graph from a crawl report."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx

from models import PageData


def load_report(filename: str = "report.json") -> dict[str, PageData]:
    """Load report.json and re-key by normalized URL (rough approximation)."""
    with open(filename, encoding="utf-8") as f:
        pages: list[PageData] = json.load(f)
    # The report doesn't store normalized keys, so use url as key
    return {page["url"]: page for page in pages}


def build_internal_graph(pages: dict[str, PageData]) -> nx.DiGraph:
    """Build a directed graph of internal links only.

    Nodes are URLs. Edges are internal links (target must have been crawled).
    """
    g = nx.DiGraph()

    # Add all crawled pages as nodes
    for url in pages:
        g.add_node(url)

    # Add edges — only keep targets that are themselves crawled pages
    for source, page in pages.items():
        for target in page["outgoing_links"]:
            if target in pages:
                g.add_edge(source, target)

    return g


def print_graph_metrics(g: nx.DiGraph) -> None:
    """Print crawl health metrics a user cares about."""
    print(f"\n=== Graph metrics ===")
    print(f"Pages (nodes): {g.number_of_nodes()}")
    print(f"Internal links (edges): {g.number_of_edges()}")

    # Orphan pages — nothing links to them
    orphans = [n for n in g.nodes if g.in_degree(n) == 0]
    print(f"Orphan pages (in-degree 0): {len(orphans)}")
    for url in orphans[:5]:  # show first 5
        print(f"  - {url}")

    # Top hubs — pages with most outbound internal links
    hubs = sorted(g.out_degree(), key=lambda x: x[1], reverse=True)[:5]
    print(f"\nTop hub pages (out-degree):")
    for url, deg in hubs:
        print(f"  {deg:3d}  {url}")

    # PageRank — which pages are most "important" by link structure
    pr = nx.pagerank(g)
    top_pr = sorted(pr.items(), key=lambda x: x[1], reverse=True)[:5]
    print(f"\nTop pages by PageRank:")
    for url, score in top_pr:
        print(f"  {score:.4f}  {url}")


def visualize_graph(
    g: nx.DiGraph,
    output_filename: str = "link_graph.png",
    max_nodes: int = 200,
) -> None:
    """Render the graph to a PNG. Truncates to max_nodes largest nodes."""
    if g.number_of_nodes() > max_nodes:
        # Keep only highest-degree nodes
        top_nodes = sorted(g.degree, key=lambda x: x[1], reverse=True)[:max_nodes]
        keep = {n for n, _ in top_nodes}
        g = g.subgraph(keep).copy()
        print(f"Truncated graph to {max_nodes} most-connected nodes")

    plt.figure(figsize=(16, 12), dpi=100)

    # Layout: kamada_kawai gives nice spread for medium graphs
    pos = nx.kamada_kawai_layout(g)

    # Node sizes by PageRank — important pages visually bigger
    try:
        pr = nx.pagerank(g)
        sizes = [1000 * pr[n] + 50 for n in g.nodes]
    except Exception:
        sizes = [100] * g.number_of_nodes()

    # Colors by degree — darker = more connected
    degrees = [g.degree(n) for n in g.nodes]

    nx.draw_networkx_nodes(
        g, pos,
        node_size=sizes,
        node_color=degrees,
        cmap=plt.cm.Blues,
        alpha=0.8,
    )
    nx.draw_networkx_edges(
        g, pos,
        edge_color="gray",
        alpha=0.4,
        arrows=True,
        arrowsize=8,
        width=0.5,
    )

    # Label only the top 10 nodes (labels on 200 nodes are unreadable)
    try:
        pr = nx.pagerank(g)
        top10 = sorted(pr.items(), key=lambda x: x[1], reverse=True)[:10]
        top10_urls = {url for url, _ in top10}
        labels = {
            n: n.replace("https://", "").replace("http://", "")[:40]
            for n in g.nodes if n in top10_urls
        }
        nx.draw_networkx_labels(g, pos, labels, font_size=6)
    except Exception:
        pass

    plt.title(
        f"Internal link graph ({g.number_of_nodes()} pages, {g.number_of_edges()} links)",
        fontsize=14,
    )
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(output_filename, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Graph saved to {output_filename}")


def generate_report(
    report_filename: str = "report.json",
    graph_filename: str = "link_graph.png",
) -> None:
    """Entry point: load report → build graph → print metrics → save image."""
    if not Path(report_filename).exists():
        print(f"No {report_filename} found — run main.py first")
        return
    pages = load_report(report_filename)
    g = build_internal_graph(pages)
    print_graph_metrics(g)
    visualize_graph(g, graph_filename)


if __name__ == "__main__":
    generate_report()
