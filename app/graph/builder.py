"""图谱构建：节点/边数据 → NetworkX DiGraph（PROJECT_PLAN.md 第 18 节）。"""

from __future__ import annotations

from app.core.enums import KnowledgeStatus, RelationType
from app.models.category import Category
from app.models.knowledge import Knowledge
from app.models.mistake import Mistake
from app.models.question import Question


def build_graph(nodes: list[dict], edges: list[dict]):
    """根据节点/边数据构建 NetworkX 有向图。

    使用 MultiDiGraph：同一对节点之间允许存在多条不同类型的关系
    （如 混合增长率 -derived_from-> 增长率 与 -prerequisite-> 增长率 并存）。
    """
    import networkx as nx

    graph = nx.MultiDiGraph()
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


def question_node(question: Question) -> dict:
    """题目节点属性（第 18 节节点类型 Question）。"""
    return {
        "id": f"q:{question.id}",
        "label": f"{question.id}",
        "kind": "question",
        "subject": question.subject,
        "module": question.module,
        "year": question.year,
        "difficulty": question.difficulty,
    }


def mistake_node(mistake: Mistake) -> dict:
    """错题节点属性（第 18 节节点类型 Mistake）。"""
    return {
        "id": f"m:{mistake.id}",
        "label": mistake.id,
        "kind": "mistake",
        "mistake_type": mistake.mistake_type.value,
        "resolved": mistake.resolved,
        "subject": mistake.subject,
    }
