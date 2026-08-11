"""图谱分析：邻居、孤立节点、子图等（PROJECT_PLAN.md 第 38 节）。"""

from __future__ import annotations

from typing import Any


def neighbors(graph, node_id: str, depth: int = 1, direction: str = "both") -> list[dict[str, Any]]:
    """返回 node_id 的邻居。direction: out / in / both。"""
    if node_id not in graph:
        return []
    if depth <= 1:
        result: list[dict[str, Any]] = []
        if direction in ("out", "both"):
            for _, target, data in graph.out_edges(node_id, data=True):
                result.append({"id": target, "direction": "out", "type": data.get("type", "")})
        if direction in ("in", "both"):
            for source, _, data in graph.in_edges(node_id, data=True):
                result.append({"id": source, "direction": "in", "type": data.get("type", "")})
        return result
    # 多跳：先取一层邻居，再去重递归
    seen: set[str] = set()
    result = []
    frontier = [node_id]
    for _ in range(depth):
        nxt: list[str] = []
        for current in frontier:
            for n in neighbors(graph, current, depth=1, direction=direction):
                if n["id"] not in seen and n["id"] != node_id:
                    seen.add(n["id"])
                    result.append(n)
                    nxt.append(n["id"])
        frontier = nxt
    return result


def isolated_nodes(graph) -> list[str]:
    """无任何关系的知识节点（孤岛，validate 会提示）。"""
    return [n for n, degree in graph.degree() if degree == 0]


def degree_stats(graph) -> dict[str, int]:
    return {
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "isolated": len(isolated_nodes(graph)),
    }


def subgraph(graph, center: str, depth: int = 2):
    """以 center 为中心、depth 跳内的诱导子图。"""
    nodes = {center}
    for n in neighbors(graph, center, depth=depth):
        nodes.add(n["id"])
    return graph.subgraph(nodes).copy()
