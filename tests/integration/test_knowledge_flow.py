"""集成测试：知识 CRUD → 搜索 → 关系 → 图谱 → 重建恢复（第 76 节验收 A-I）。"""

from __future__ import annotations

import json
import shutil

from app.core.enums import KnowledgeStatus, RelationType
from app.services.graph import GraphService
from app.services.knowledge import KnowledgeService


def test_full_knowledge_flow(settings, service):
    """验收 A+B+C：添加 → 自动分类 → 文件落盘 → 搜索命中。"""
    knowledge = service.add("增长率", summary="增长率是资料分析的核心概念")
    assert knowledge.category == ["行测", "资料分析", "增长"]  # C：自动分类

    file_path = settings.abs_path(settings.knowledge_dir) / "行测" / "资料分析" / "增长" / "增长率.md"
    assert file_path.exists()  # A：生成合法 Markdown

    results = service.search("增长率")  # B：搜索
    assert any(k.title == "增长率" for k in results)


def test_relation_and_graph(settings, service):
    """验收 D+E：建立关系 → 图谱导出。"""
    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"])
    service.add("增长量", auto_classify=False, category=["行测", "资料分析", "增长"])

    updated = service.add_relation("增长率", "增长量", RelationType.RELATED)
    assert any(r.target == "增长量" for r in updated.relations)
    assert len(service.list_relations()) == 1

    graph = GraphService(service.sqlite, service.taxonomy, settings).build()
    assert graph.has_edge("xingce-ziliaofenxi-zengzhang-zengzhanglv", "xingce-ziliaofenxi-zengzhang-zengzhangliang")
    assert settings.graph_json_path.exists()  # E
    assert settings.graphml_path.exists()

    data = json.loads(settings.graph_json_path.read_text(encoding="utf-8"))
    assert data["meta"]["nodes"] > 80  # 分类节点 + 2 知识节点
    assert data["meta"]["edges"] >= 76 + 3  # 分类树 + 归属 + 关系


def test_rebuild_recovers_after_db_deletion(settings, service):
    """验收 I：删除数据库后 rebuild 可恢复。"""
    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"])
    service.add("增长量", auto_classify=False, category=["行测", "资料分析", "增长"])
    service.add_relation("增长率", "增长量", RelationType.RELATED)

    db_path = settings.db_path
    assert db_path.exists()
    db_path.unlink()  # 模拟数据库丢失（第 68 节）

    service.rebuild()
    assert db_path.exists()
    stats = service.stats()
    assert stats["knowledge_total"] == 2
    assert stats["relations"] >= 1
    assert service.search("增长率")


def test_merge_deprecates_source(settings, service):
    """第 30 节：A B → A，B deprecated。"""
    a = service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"])
    # 增长率公式 与 增长率 判为同簇（第 29 节），需 --force 语义创建后再合并
    b = service.add("增长率公式", auto_classify=False, category=["行测", "资料分析", "增长"], allow_duplicate=True)
    merged = service.merge(a.id, b.id)
    assert merged.title == "增长率"
    deprecated = service.get(b.id)
    assert deprecated.status == KnowledgeStatus.DEPRECATED
    assert "合并自" in merged.content


def test_update_moves_file(settings, service):
    knowledge = service.add("增长量", auto_classify=False, category=["行测", "资料分析", "增长"])
    updated = service.update(knowledge.id, category=["行测", "数量关系"], importance=5)
    assert updated.category == ["行测", "数量关系"]
    assert updated.importance == 5
    assert not (settings.abs_path(settings.knowledge_dir) / "行测" / "资料分析" / "增长" / "增长量.md").exists()
    assert (settings.abs_path(settings.knowledge_dir) / "行测" / "数量关系" / "增长量.md").exists()
