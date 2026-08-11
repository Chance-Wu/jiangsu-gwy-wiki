"""图谱构建：节点/边数据 → NetworkX DiGraph（PROJECT_PLAN.md 第 18 节）。"""

from __future__ import annotations

from app.core.enums import KnowledgeStatus, RelationType
from app.models.category import Category
from app.models.knowledge import Knowledge


def build_graph(nodes: list[dict], edges: list[dict]):
    """根据节点/边数据构建 NetworkX 有向图。"""
    import networkx as nx

    graph = nx.DiGraph()
    for node in nodes:
        attrs = dict(node)
        node_id = attrs.pop("id")
        graph.add_node(node_id, **attrs)
    for edge in edges:
        graph.add_edge(edge["source"], edge["target"], type=edge.get("type", RelationType.RELATED.value))
    return graph


def knowledge_node(knowledge: Knowledge) -> dict:
    """知识点节点属性（属性均为可序列化标量）。"""
    status = knowledge.status.value if isinstance(knowledge.status, KnowledgeStatus) else str(knowledge.status)
    return {
        "id": knowledge.id,
        "label": knowledge.title,
        "kind": "knowledge",
        "category": knowledge.category_path,
        "type": knowledge.type.value,
        "status": status,
        "importance": knowledge.importance,
        "difficulty": knowledge.difficulty,
        "verified": knowledge.verified,
    }


def category_node(category: Category) -> dict:
    """分类节点属性。"""
    return {
        "id": f"cat:{category.path_str}",
        "label": category.name,
        "kind": "category",
        "category": category.path_str,
        "subject": category.subject,
        "level": category.level,
    }
