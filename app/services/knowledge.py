"""知识服务：CRUD + 管道 + 关系 + 合并（PROJECT_PLAN.md 第 26-30/56 节）。"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from app.collector.base import InboxStore
from app.core.config import Settings, get_settings
from app.core.enums import KnowledgeStatus, KnowledgeType, RelationType
from app.core.exceptions import (
    DuplicateKnowledgeError,
    GwyikiValidationError,
    KnowledgeNotFoundError,
    TaxonomyError,
)
from app.extractor.category import CategoryClassifier
from app.extractor.duplicate import DuplicateDetector, DuplicateMatch
from app.extractor.relation import RelationExtractor
from app.extractor.validator import Issue, Validator
from app.llm.client import LLMClient
from app.models.knowledge import Knowledge, KnowledgeCandidate, RelationRef
from app.models.relation import KnowledgeRelation
from app.repository.markdown import MarkdownRepository
from app.repository.mistake import MistakeRepository
from app.repository.question import QuestionRepository
from app.repository.sqlite import SqliteRepository
from app.services.graph import GraphService
from app.services.taxonomy import TaxonomyStore

logger = logging.getLogger("gwyiki.service")


@dataclass
class AddResult:
    """add_candidate 的结果。"""

    created: bool
    knowledge: Knowledge | None = None
    duplicates: list[DuplicateMatch] = field(default_factory=list)


class KnowledgeService:
    """知识库业务入口：Markdown 是 Source of Truth，SQLite 与 Graph 均为可重建索引。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.markdown = MarkdownRepository(self.settings)
        self.sqlite = SqliteRepository(self.settings)
        self.taxonomy = TaxonomyStore(self.settings)
        self.llm = LLMClient(self.settings)
        self.classifier = CategoryClassifier(self.taxonomy, self.llm, self.markdown)
        self.dedupe = DuplicateDetector(self.markdown)
        self.validator = Validator(self.taxonomy, self.markdown)
        self.relation_extractor = RelationExtractor(self.llm, self.markdown)

    # ---------- 创建 ----------

    def add(
        self,
        title: str,
        category: list[str] | None = None,
        content: str | None = None,
        summary: str = "",
        ktype: KnowledgeType = KnowledgeType.CONCEPT,
        difficulty: int = 2,
        importance: int = 3,
        tags: list[str] | None = None,
        source: str = "",
        status: KnowledgeStatus = KnowledgeStatus.PUBLISHED,
        auto_classify: bool = True,
        allow_duplicate: bool = False,
        rebuild_index: bool = True,
    ) -> Knowledge:
        """手动创建知识点（第 76 节验收 A）。查重 → 分类 → 写 Markdown → 重建索引。"""
        title = title.strip()
        if not title:
            raise GwyikiValidationError("标题不能为空")

        duplicates = self.dedupe.check(title, content or summary)
        if duplicates and not allow_duplicate:
            best = duplicates[0]
            raise DuplicateKnowledgeError(
                f"与「{best.existing.title}」重复（{best.reason}）。"
                "如确认新增请加 --force，或先执行 gwyiki knowledge merge"
            )

        category_path: list[str] = []
        if category:
            resolved = self.taxonomy.resolve(category)
            if resolved is None:
                raise TaxonomyError(f"分类不存在: {'/'.join(category)}（gwyiki taxonomy list 查看分类树）")
            category_path = list(resolved.path)
        elif auto_classify:
            category_path = self.classifier.classify(title, content or summary)

        knowledge = Knowledge(
            title=title,
            category=category_path,
            type=ktype,
            summary=summary,
            content=content or "",
            difficulty=difficulty,
            importance=importance,
            status=status,
            tags=tags or [],
            source=source,
            verified=False,
            confidence=0.9,
            generated_by="cli" if not source else "manual",
        )
        path = self.markdown.write(knowledge)
        knowledge.file_path = self.markdown.relative(path)
        if rebuild_index:
            self.rebuild()
        return knowledge

    def add_candidate(
        self,
        candidate: KnowledgeCandidate,
        status: KnowledgeStatus = KnowledgeStatus.CANDIDATE,
        rebuild_index: bool = True,
    ) -> AddResult:
        """AI 候选入库（第 16 节）：校验 → 查重 → 分类 → 落盘（状态 candidate）。"""
        self.validator.require_valid_candidate(candidate)

        content_for_dupe = "\n".join(
            [candidate.summary, *candidate.core_points, *candidate.formulas, *candidate.common_mistakes]
        )
        duplicates = self.dedupe.check(candidate.title, content_for_dupe)
        if duplicates:
            return AddResult(created=False, duplicates=duplicates)

        category = (
            list(candidate.category)
            if candidate.category
            else self.classifier.classify(candidate.title, candidate.summary)
        )
        knowledge = Knowledge(
            title=candidate.title.strip(),
            category=category,
            type=candidate.type,
            summary=candidate.summary,
            content=candidate.build_content(),
            difficulty=candidate.difficulty,
            importance=candidate.importance,
            status=status,
            tags=list(candidate.tags),
            source=candidate.source,
            verified=False,
            confidence=candidate.confidence,
            generated_by="extractor",
        )

        # 候选的 prerequisites / related_knowledge → 显式关系（仅指向已存在的知识）
        existing_by_title = {k.title: k for k in self.markdown.get_all()}
        for suggestion in self.relation_extractor.from_candidate(candidate):
            target = existing_by_title.get(suggestion.target_id)
            if target is None:
                continue
            knowledge.relations.append(
                RelationRef(target=target.title, type=suggestion.relation_type, confidence=suggestion.confidence)
            )

        path = self.markdown.write(knowledge)
        knowledge.file_path = self.markdown.relative(path)
        if rebuild_index:
            self.rebuild()
        return AddResult(created=True, knowledge=knowledge)

    # ---------- 读取 ----------

    def get(self, ref: str) -> Knowledge:
        return self.markdown.require(ref)

    def list(self, status: KnowledgeStatus | None = None) -> list[Knowledge]:
        knowledges = self.markdown.get_all()
        if status is None:
            return knowledges
        return [k for k in knowledges if k.status == status]

    def search(self, query: str, limit: int = 20) -> list[Knowledge]:
        return self.sqlite.search(query, limit=limit)

    # ---------- 更新 / 删除 ----------

    def update(self, ref: str, rebuild_index: bool = True, **fields: Any) -> Knowledge:
        """更新知识字段；标题/分类变化时自动迁移文件。"""
        knowledge = self.markdown.require(ref)
        allowed = {
            "title", "summary", "content", "category", "type", "difficulty",
            "importance", "status", "tags", "source", "verified", "confidence",
            "related", "relations",
        }
        unknown = set(fields) - allowed
        if unknown:
            raise GwyikiValidationError(f"不支持的字段: {', '.join(sorted(unknown))}")

        if "category" in fields and fields["category"]:
            resolved = self.taxonomy.resolve(fields["category"])
            if resolved is None:
                raise TaxonomyError(f"分类不存在: {'/'.join(fields['category'])}")
            fields["category"] = list(resolved.path)

        updated = knowledge.model_copy(update=fields)
        old_path = self.markdown.root / knowledge.file_path
        new_path = self.markdown.path_for(updated)
        self.markdown.write(updated)
        if old_path != new_path and old_path.exists():
            old_path.unlink()
            logger.info("moved knowledge file: %s -> %s", knowledge.file_path, self.markdown.relative(new_path))
        if rebuild_index:
            self.rebuild()
        return self.markdown.require(updated.id or knowledge.id)

    def delete(self, ref: str, rebuild_index: bool = True) -> bool:
        """删除知识点文件（第 63 节：危险操作，CLI 层需要人工确认）。"""
        deleted = self.markdown.delete(ref)
        if deleted and rebuild_index:
            self.rebuild()
        return deleted

    def merge(self, target_ref: str, source_ref: str, rebuild_index: bool = True) -> Knowledge:
        """合并（第 30 节）：A B → A，B 标记 deprecated，保留文件与 Git 历史。"""
        target = self.markdown.require(target_ref)
        source = self.markdown.require(source_ref)
        if target.id == source.id:
            raise GwyikiValidationError("不能合并同一个知识点")

        merged_content = (
            target.content.strip()
            + f"\n\n---\n\n## 附：合并自「{source.title}」\n\n"
            + source.content.strip()
        )
        merged = target.model_copy(
            update={
                "content": merged_content,
                "related": list(dict.fromkeys([*target.related, *source.related])),
                "relations": self._dedupe_relations([*target.relations, *source.relations]),
            }
        )
        deprecated = source.model_copy(update={"status": KnowledgeStatus.DEPRECATED})
        self.markdown.write(merged)
        self.markdown.write(deprecated)
        logger.info("merged %s into %s; %s -> deprecated", source.id, target.id, source.id)
        if rebuild_index:
            self.rebuild()
        return self.markdown.require(merged.id)

    @staticmethod
    def _dedupe_relations(refs: list[RelationRef]) -> list[RelationRef]:
        seen: set[tuple[str, str]] = set()
        result: list[RelationRef] = []
        for ref in refs:
            key = (ref.target, ref.type.value)
            if key in seen:
                continue
            seen.add(key)
            result.append(ref)
        return result

    # ---------- 关系 ----------

    def add_relation(
        self,
        source_ref: str,
        target_ref: str,
        relation_type: RelationType = RelationType.RELATED,
        confidence: float = 1.0,
        rebuild_index: bool = True,
    ) -> Knowledge:
        """在源知识的 frontmatter relations 中追加一条关系（第 76 节验收 D）。"""
        source = self.markdown.require(source_ref)
        target = self.markdown.require(target_ref)
        if source.id == target.id:
            raise GwyikiValidationError("不能与自身建立关系")
        existing = [r for r in source.relations if r.target == target.title and r.type == relation_type]
        if not existing:
            source.relations.append(RelationRef(target=target.title, type=relation_type, confidence=confidence))
            self.markdown.write(source)
            if rebuild_index:
                self.rebuild()
        return self.markdown.require(source.id)

    def remove_relation(
        self,
        source_ref: str,
        target_ref: str,
        relation_type: RelationType | None = None,
        rebuild_index: bool = True,
    ) -> Knowledge:
        source = self.markdown.require(source_ref)
        target = self.markdown.require(target_ref)
        before = len(source.relations)
        source.relations = [
            r
            for r in source.relations
            if not (r.target == target.title and (relation_type is None or r.type == relation_type))
        ]
        if len(source.relations) != before:
            self.markdown.write(source)
            if rebuild_index:
                self.rebuild()
        return self.markdown.require(source.id)

    def list_relations(self) -> list[KnowledgeRelation]:
        """关系以 Markdown 为准（Source of Truth）。"""
        result: list[KnowledgeRelation] = []
        for k in self.markdown.get_all():
            for ref in k.related:
                result.append(
                    KnowledgeRelation(
                        source_id=k.id,
                        target_id=ref,
                        relation_type=RelationType.RELATED,
                        confidence=1.0,
                    )
                )
            for rel in k.relations:
                result.append(
                    KnowledgeRelation(
                        source_id=k.id,
                        target_id=rel.target,
                        relation_type=rel.type,
                        confidence=rel.confidence,
                    )
                )
        return result

    # ---------- 重建 / 校验 / 统计 ----------

    def rebuild(self) -> None:
        """从 Markdown + Inbox 重建 SQLite 索引与图谱（第 56/68 节）。"""
        knowledges = self.markdown.get_all()
        questions = QuestionRepository(self.settings).get_all()
        mistakes = MistakeRepository(self.settings).get_all()
        events = [event for _, event in InboxStore(self.settings).list()]
        self.sqlite.rebuild_index(
            self.taxonomy.categories, knowledges, questions, mistakes, events
        )
        graph_service = GraphService(self.sqlite, self.taxonomy, self.settings)
        graph = graph_service.build()
        logger.info(
            "rebuild done: %d knowledge, %d questions, %d mistakes, graph %d nodes / %d edges",
            len(knowledges),
            len(questions),
            len(mistakes),
            graph.number_of_nodes(),
            graph.number_of_edges(),
        )

    def validate_all(self) -> list[Issue]:
        return self.validator.validate_all()

    def stats(self) -> dict:
        stats = self.sqlite.stats()
        issues = self.validate_all()
        stats["validate_errors"] = sum(1 for i in issues if i.severity == "error")
        stats["validate_warnings"] = sum(1 for i in issues if i.severity == "warning")
        stats["llm"] = self.llm.describe()
        return stats
