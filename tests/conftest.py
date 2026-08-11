"""pytest 共享夹具：在临时目录中搭建最小项目（taxonomy + templates）。"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.core.config import Settings
from app.models.db import Base
from app.services.knowledge import KnowledgeService

PROJECT_SRC = Path(__file__).resolve().parents[1]


@pytest.fixture
def project_dir(tmp_path: Path) -> Path:
    """临时项目目录，含 taxonomy/ 与 templates/。"""
    taxonomy_dir = tmp_path / "taxonomy"
    templates_dir = tmp_path / "templates"
    taxonomy_dir.mkdir()
    templates_dir.mkdir()
    for f in (PROJECT_SRC / "taxonomy").glob("*.yaml"):
        shutil.copy(f, taxonomy_dir / f.name)
    for f in (PROJECT_SRC / "templates").glob("*.j2"):
        shutil.copy(f, templates_dir / f.name)
    return tmp_path


@pytest.fixture
def settings(project_dir: Path) -> Settings:
    """指向临时项目目录的配置（LLM 关闭）。"""
    return Settings(
        app_name="gwyiki-test",
        log_level="WARNING",
        knowledge_dir=project_dir / "knowledge",
        questions_dir=project_dir / "questions",
        mistakes_dir=project_dir / "mistakes",
        taxonomy_dir=project_dir / "taxonomy",
        sources_dir=project_dir / "sources",
        inbox_dir=project_dir / "sources" / "inbox",
        graph_dir=project_dir / "graph",
        data_dir=project_dir / "data",
        templates_dir=project_dir / "templates",
        logs_dir=project_dir / "logs",
    )


@pytest.fixture
def service(settings: Settings) -> KnowledgeService:
    """初始化好的 KnowledgeService（每次测试独立临时库）。"""
    return KnowledgeService(settings)
