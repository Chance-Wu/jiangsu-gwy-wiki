"""图谱导出：GraphML + JSON（PROJECT_PLAN.md 第 5.3 节）。"""

from __future__ import annotations

import json
from pathlib import Path


def export_json(graph, path: Path) -> None:
    """导出为 JSON（graph/knowledge.json）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "meta": {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges()},
        "nodes": [
            {"id": node, **{k: v for k, v in attrs.items()}}
            for node, attrs in graph.nodes(data=True)
        ],
        "edges": [
            {"source": u, "target": v, **{k: val for k, val in attrs.items() if k != "type"}, "type": attrs.get("type", "")}
            for u, v, attrs in graph.edges(data=True)
        ],
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def export_graphml(graph, path: Path) -> None:
    """导出为 GraphML（graph/knowledge.graphml），供 Gephi/Obsidian 插件等使用。"""
    import networkx as nx

    path.parent.mkdir(parents=True, exist_ok=True)
    nx.write_graphml(graph, str(path), encoding="utf-8")
