"""集成测试：import 资料导入（第 34 节）。"""

from __future__ import annotations

import shutil
from pathlib import Path

from app.services.sync import InboxService

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_import_markdown_and_archive(settings, tmp_path):
    # 准备导入目录：一个 .md（带 frontmatter）+ 一个非 md 资料
    src = tmp_path / "materials_in"
    src.mkdir()
    shutil.copy(FIXTURES / "sample_knowledge.md", src / "sample.md")
    (src / "讲义.pdf").write_bytes(b"%PDF-1.4 fake")

    report = InboxService(settings).import_materials(str(src))

    assert report.imported == 1
    assert report.archived == 1

    # .md 入库（保留 frontmatter 分类）
    knowledge = settings.abs_path(settings.knowledge_dir) / "行测" / "资料分析" / "增长" / "增长率.md"
    assert knowledge.exists()

    # 非 md 归档并写事件
    materials = settings.abs_path(settings.sources_dir) / "materials"
    assert (materials / "讲义.pdf").exists()
    from app.collector.base import InboxStore

    events = InboxStore(settings).list()
    assert any(e.event_type.value == "manual_import" for _, e in events)


def test_import_duplicate_skipped(settings, tmp_path):
    src = tmp_path / "materials_in"
    src.mkdir()
    shutil.copy(FIXTURES / "sample_knowledge.md", src / "sample.md")
    InboxService(settings).import_materials(str(src))
    shutil.copy(FIXTURES / "sample_knowledge.md", src / "sample2.md")
    report = InboxService(settings).import_materials(str(src))
    # 两个 .md 都与库中「增长率」重复（原文件保留在导入目录，未删除）
    assert report.imported == 0
    assert report.duplicates == 2
