"""图谱数据仓库：从 SQLite + Taxonomy 读取节点与边（PROJECT_PLAN.md 第 18 节）。"""

from __future__ import annotations

from app.core.enums import RelationType
from app.graph.builder import category_node, knowledge_node, mistake_node, question_node
from app.repository.sqlite import SqliteRepository
from app.services.taxonomy import TaxonomyStore


class GraphRepository:
    """把 SQLite 索引中的知识/题目/错题与分类组装成图谱输入。"""

    def __init__(self, sqlite: SqliteRepository, taxonomy: TaxonomyStore) -> None:
        self.sqlite = sqlite
        self.taxonomy = taxonomy

    def node_data(self) -> list[dict]:
        nodes = [category_node(cat) for cat in self.taxonomy.categories]
        nodes.extend(knowledge_node(k) for k in self.sqlite.list_knowledge())
        nodes.extend(question_node(q) for q in self.sqlite.list_questions())
        nodes.extend(mistake_node(m) for m in self.sqlite.list_mistakes())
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
        knowledge_by_ref = {k.id: k for k in self.sqlite.list_knowledge()}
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
        # 知识 -tested_by-> 题目（第 17 节）
        for q in self.sqlite.list_questions():
            for ref in q.knowledge:
                knowledge = knowledge_by_ref.get(ref)
                if knowledge is None:
                    knowledge = next((k for k in knowledge_by_ref.values() if k.title == ref), None)
                if knowledge is not None:
                    edges.append(
                        {
                            "source": knowledge.id,
                            "target": f"q:{q.id}",
                            "type": RelationType.TESTED_BY.value,
                        }
                    )
        # 错题 -related-> 知识点
        for m in self.sqlite.list_mistakes():
            if not m.knowledge_id:
                continue
            knowledge = knowledge_by_ref.get(m.knowledge_id)
            if knowledge is None:
                knowledge = next((k for k in knowledge_by_ref.values() if k.title == m.knowledge_id), None)
            if knowledge is not None:
                edges.append(
                    {"source": f"m:{m.id}", "target": knowledge.id, "type": RelationType.RELATED.value}
                )
        return edges
