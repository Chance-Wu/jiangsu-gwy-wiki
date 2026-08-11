"""图谱数据仓库：从 SQLite + Taxonomy 读取节点与边（PROJECT_PLAN.md 第 18 节）。"""

from __future__ import annotations

from app.core.enums import RelationType
from app.graph.builder import category_node, knowledge_node
from app.repository.sqlite import SqliteRepository
from app.services.taxonomy import TaxonomyStore


class GraphRepository:
    """把 SQLite 索引中的知识与分类组装成图谱输入。"""

    def __init__(self, sqlite: SqliteRepository, taxonomy: TaxonomyStore) -> None:
        self.sqlite = sqlite
        self.taxonomy = taxonomy

    def node_data(self) -> list[dict]:
        nodes = [category_node(cat) for cat in self.taxonomy.categories]
        nodes.extend(knowledge_node(k) for k in self.sqlite.list_knowledge())
        return nodes

    def edge_data(self) -> list[dict]:
        edges: list[dict] = []
        # 分类树结构（cat:A/B → cat:A）
        for cat in self.taxonomy.categories:
            if cat.parent_path is not None:
                edges.append(
                    {
                        "source": f"cat:{cat.path_str}",
                        "target": f"cat:{'/'.join(cat.parent_path)}",
                        "type": RelationType.BELONGS_TO.value,
                    }
                )
        # 知识 → 分类归属
        for k in self.sqlite.list_knowledge():
            if k.category:
                edges.append(
                    {
                        "source": k.id,
                        "target": f"cat:{k.category_path}",
                        "type": RelationType.BELONGS_TO.value,
                    }
                )
        # 知识间关系
        for source, target, rel_type in self.sqlite.relation_triples():
            edges.append({"source": source, "target": target, "type": rel_type})
        return edges
