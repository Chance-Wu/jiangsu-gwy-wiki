"""图谱服务（PROJECT_PLAN.md 第 18/34 节）：构建、导出、局部查看。"""

from __future__ import annotations

import logging

from app.core.config import Settings, get_settings
from app.core.exceptions import KnowledgeNotFoundError
from app.graph.analyzer import degree_stats, neighbors, subgraph
from app.graph.builder import build_graph
from app.graph.exporter import export_graphml, export_json
from app.repository.graph import GraphRepository
from app.repository.sqlite import SqliteRepository
from app.services.taxonomy import TaxonomyStore

logger = logging.getLogger("gwyiki.graph")


class GraphService:
    """把 SQLite 索引组装成 NetworkX 图谱并导出。"""

    def __init__(
        self,
        sqlite: SqliteRepository | None = None,
        taxonomy: TaxonomyStore | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.sqlite = sqlite or SqliteRepository(self.settings)
        self.taxonomy = taxonomy or TaxonomyStore(self.settings)
        self.repo = GraphRepository(self.sqlite, self.taxonomy)

    def build(self):
        """构建并导出 graph/knowledge.json 与 graph/knowledge.graphml（验收 E）。"""
        graph = build_graph(self.repo.node_data(), self.repo.edge_data())
        export_json(graph, self.settings.graph_json_path)
        export_graphml(graph, self.settings.graphml_path)
        logger.info(
            "graph exported: %d nodes / %d edges -> %s, %s",
            graph.number_of_nodes(),
            graph.number_of_edges(),
            self.settings.graph_json_path.name,
            self.settings.graphml_path.name,
        )
        return graph

    def show(self, ref: str, depth: int = 2) -> dict:
        """查看某个知识点在图谱中的局部视图（第 38 节）。"""
        node_id = self._resolve_node(ref)
        graph = build_graph(self.repo.node_data(), self.repo.edge_data())
        if node_id not in graph:
            raise KnowledgeNotFoundError(f"图中不存在节点: {ref!r}")
        sub = subgraph(graph, node_id, depth=depth)
        return {
            "center": node_id,
            "depth": depth,
            "nodes": [{"id": n, **attrs} for n, attrs in sub.nodes(data=True)],
            "edges": [
                {"source": u, "target": v, "type": attrs.get("type", "")}
                for u, v, attrs in sub.edges(data=True)
            ],
            "neighbors": neighbors(graph, node_id, depth=1),
        }

    def stats(self) -> dict:
        graph = build_graph(self.repo.node_data(), self.repo.edge_data())
        return degree_stats(graph)

    def _resolve_node(self, ref: str) -> str:
        """ref 可以是 slug / 标题 / cat:路径。"""
        if ref.startswith("cat:"):
            return ref
        for k in self.sqlite.list_knowledge():
            if k.id == ref or k.title == ref:
                return k.id
        raise KnowledgeNotFoundError(f"知识不存在: {ref!r}")
