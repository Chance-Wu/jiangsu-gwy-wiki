"""Inbox Worker（PROJECT_PLAN.md 第 22/26/48 节）。

Inbox 事件 → Knowledge Extractor → 分类 → 查重 → 写 Markdown → 重建索引/图谱。
职责分离：本模块只做分析编排，保存由 Repository 负责。
"""

from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from app.collector.base import InboxStore
from app.collector.markdown import import_material_event
from app.core.config import Settings, get_settings
from app.core.enums import EventStatus
from app.extractor.knowledge import KnowledgeExtractor
from app.models.event import KnowledgeEvent
from app.services.knowledge import KnowledgeService

logger = logging.getLogger("gwyiki.sync")


@dataclass
class ProcessReport:
    """inbox process 的处理报告。"""

    total: int = 0
    processed: int = 0
    failed: int = 0
    skipped: int = 0
    created: int = 0
    duplicates: int = 0
    details: list[str] = field(default_factory=list)


@dataclass
class ImportReport:
    """import 的处理报告。"""

    imported: int = 0
    duplicates: int = 0
    archived: int = 0
    failed: int = 0
    details: list[str] = field(default_factory=list)


class InboxService:
    """Inbox 处理与资料导入。"""

    def __init__(self, settings: Settings | None = None, knowledge_service: KnowledgeService | None = None) -> None:
        self.settings = settings or get_settings()
        self.inbox = InboxStore(self.settings)
        self.knowledge = knowledge_service or KnowledgeService(self.settings)
        self.extractor = KnowledgeExtractor(self.knowledge.llm, self.knowledge.taxonomy)

    # ---------- 查看 ----------

    def list(self) -> list[KnowledgeEvent]:
        return [event for _, event in self.inbox.list()]

    def pending_count(self) -> int:
        return len(self.inbox.pending())

    # ---------- 处理（第 72 节闭环） ----------

    def process(self, event_ids: list[str] | None = None) -> ProcessReport:
        if event_ids:
            items = [item for item in self.inbox.list() if item[1].event_id in event_ids]
        else:
            items = self.inbox.pending()
        report = ProcessReport(total=len(items))
        any_change = False

        for path, event in items:  # noqa: B007 - path 预留
            self.inbox.update_status(event, EventStatus.PROCESSING)
            try:
                candidates = self.extractor.extract(event.content, source=event.source.value)
                if not candidates:
                    report.skipped += 1
                    report.details.append(f"{event.event_id}: 未提取到知识")
                for candidate in candidates:
                    result = self.knowledge.add_candidate(candidate, rebuild_index=False)
                    if result.created:
                        report.created += 1
                        any_change = True
                        report.details.append(
                            f"{event.event_id}: 创建「{candidate.title}」"
                            f"（分类: {'/'.join(result.knowledge.category) if result.knowledge else '-'}）"
                        )
                    else:
                        report.duplicates += 1
                        dup = result.duplicates[0] if result.duplicates else None
                        report.details.append(
                            f"{event.event_id}: 「{candidate.title}」与"
                            f"「{dup.existing.title if dup else '已有知识'}」重复，跳过"
                            "（可 gwyiki knowledge add --force 或 gwyiki knowledge merge）"
                        )
                self.inbox.update_status(event, EventStatus.PROCESSED)
                report.processed += 1
            except Exception as exc:  # noqa: BLE001 - 单事件失败不应中断整批
                report.failed += 1
                self.inbox.update_status(event, EventStatus.FAILED)
                logger.exception("处理事件失败: %s", event.event_id)
                report.details.append(f"{event.event_id}: 失败 -> {exc}")

        if any_change:
            self.knowledge.rebuild()
        return report

    # ---------- 资料导入（第 34 节） ----------

    def import_materials(self, directory: str | Path) -> ImportReport:
        """导入目录：.md 作为知识入库；其他资料归档到 sources/materials 并写事件。"""
        src = self.settings.abs_path(directory)
        if not src.is_dir():
            raise FileNotFoundError(f"目录不存在: {src}")
        materials_dir = self.settings.abs_path(self.settings.sources_dir) / "materials"
        materials_dir.mkdir(parents=True, exist_ok=True)
        report = ImportReport()

        for file_path in sorted(src.iterdir()):
            if file_path.is_dir() or file_path.name.startswith("."):
                continue
            try:
                if file_path.suffix.lower() == ".md":
                    self._import_markdown(file_path, report)
                else:
                    dest = materials_dir / file_path.name
                    shutil.move(str(file_path), str(dest))
                    self.inbox.write(import_material_event(dest.name))
                    report.archived += 1
                    report.details.append(f"归档: {file_path.name} -> sources/materials/")
            except Exception as exc:  # noqa: BLE001
                report.failed += 1
                logger.exception("导入失败: %s", file_path)
                report.details.append(f"{file_path.name}: 失败 -> {exc}")
        return report

    def _import_markdown(self, file_path: Path, report: ImportReport) -> None:
        import frontmatter

        post = frontmatter.load(file_path)
        title = post.metadata.get("title") or file_path.stem
        content = post.content or ""
        category = list(post.metadata.get("category") or []) if isinstance(post.metadata.get("category"), list) else []
        try:
            self.knowledge.add(
                title=str(title),
                category=category or None,
                content=content,
                summary=str(post.metadata.get("summary") or ""),
                tags=list(post.metadata.get("tags") or []),
                source="import",
                rebuild_index=False,
            )
            report.imported += 1
            report.details.append(f"导入知识: {title}")
        except Exception as exc:  # noqa: BLE001 - 重复等异常进入 duplicates
            from app.core.exceptions import DuplicateKnowledgeError

            if isinstance(exc, DuplicateKnowledgeError):
                report.duplicates += 1
                report.details.append(f"{title}: 重复，跳过（{exc}）")
            else:
                raise
