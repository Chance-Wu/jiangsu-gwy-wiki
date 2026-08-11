"""校验器（PROJECT_PLAN.md 第 44/59 节）。

检查：Frontmatter 完整性、分类合法性、重复标题、无效链接（related/relations）、
孤立知识、文件路径一致性、Graph 一致性。
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.enums import KnowledgeStatus, KnowledgeType, RelationType
from app.core.exceptions import GwyikiValidationError
from app.core.text import normalize_title
from app.models.knowledge import KNOWLEDGE_FRONTMATTER_FIELDS, Knowledge, KnowledgeCandidate
from app.repository.markdown import MarkdownRepository
from app.services.taxonomy import TaxonomyStore


@dataclass
class Issue:
    """一条校验问题。"""

    severity: str  # error | warning | info
    category: str  # frontmatter | taxonomy | duplicate | link | structure
    message: str
    ref: str = ""

    def __str__(self) -> str:
        prefix = {"error": "✗", "warning": "!", "info": "·"}.get(self.severity, "·")
        return f"{prefix} [{self.category}] {self.message} ({self.ref})"


class Validator:
    """校验单个知识、候选与全库。"""

    def __init__(self, taxonomy: TaxonomyStore, markdown: MarkdownRepository) -> None:
        self.taxonomy = taxonomy
        self.markdown = markdown

    # ---------- 单个知识 ----------

    def validate_knowledge(
        self, knowledge: Knowledge, all_knowledge: list[Knowledge] | None = None
    ) -> list[Issue]:
        issues: list[Issue] = []
        all_knowledge = all_knowledge if all_knowledge is not None else self.markdown.get_all()
        ref = knowledge.id or knowledge.title or knowledge.file_path

        # frontmatter 完整性
        if not knowledge.id:
            issues.append(Issue("error", "frontmatter", "缺少 id", ref))
        if not knowledge.title:
            issues.append(Issue("error", "frontmatter", "缺少 title", ref))
        if not knowledge.category:
            issues.append(Issue("warning", "frontmatter", "缺少分类 category", ref))
        elif not self.taxonomy.is_valid_path(knowledge.category):
            issues.append(
                Issue(
                    "error",
                    "taxonomy",
                    f"分类不合法: {'/'.join(knowledge.category)}（分类树中不存在）",
                    ref,
                )
            )

        # 文件路径一致性
        expected = self.markdown.path_for(knowledge)
        actual = self.markdown.root / knowledge.file_path
        if knowledge.file_path and expected.resolve() != actual.resolve():
            issues.append(
                Issue(
                    "warning",
                    "structure",
                    f"文件位置与分类路径不一致，期望: {self.markdown.relative(expected)}",
                    ref,
                )
            )

        # 重复标题
        normalized = normalize_title(knowledge.title) if knowledge.title else ""
        for other in all_knowledge:
            if other.id == knowledge.id or other.file_path == knowledge.file_path:
                continue
            if other.title and normalize_title(other.title) == normalized and normalized:
                issues.append(
                    Issue("warning", "duplicate", f"与其他知识标题重复: {other.title}", ref)
                )
                break

        # 无效链接
        by_title = {k.title: k for k in all_knowledge}
        by_slug = {k.id: k for k in all_knowledge}
        for related in knowledge.related:
            if related not in by_title and related not in by_slug:
                issues.append(Issue("warning", "link", f"related 指向不存在的知识: {related}", ref))
        for rel in knowledge.relations:
            if rel.target not in by_title and rel.target not in by_slug:
                issues.append(
                    Issue("warning", "link", f"relations 指向不存在的知识: {rel.target}", ref)
                )

        # 孤立知识（无任何出/入关系）
        referenced_by_others = any(
            k.id != knowledge.id
            and (
                knowledge.title in k.related
                or knowledge.id in k.related
                or any(r.target in (knowledge.title, knowledge.id) for r in k.relations)
            )
            for k in all_knowledge
        )
        if not knowledge.related and not knowledge.relations and not referenced_by_others:
            issues.append(Issue("info", "structure", "孤立知识（无关联关系）", ref))

        return issues

    # ---------- 候选 ----------

    def validate_candidate(self, candidate: KnowledgeCandidate) -> list[str]:
        """返回候选的问题列表（空列表表示可用）。"""
        problems: list[str] = []
        if not candidate.title.strip():
            problems.append("缺少标题")
        if len(candidate.title) > 60:
            problems.append("标题过长（建议 <= 60 字）")
        if candidate.category and not self.taxonomy.is_valid_path(candidate.category):
            problems.append(f"分类不合法: {'/'.join(candidate.category)}")
        if candidate.confidence < 0.4:
            problems.append(f"置信度过低: {candidate.confidence:.2f}")
        return problems

    # ---------- 全库 ----------

    def validate_all(self) -> list[Issue]:
        knowledges = self.markdown.get_all()
        issues: list[Issue] = []
        for k in knowledges:
            issues.extend(self.validate_knowledge(k, knowledges))
        # 无 frontmatter 的文件
        issues.extend(self._missing_frontmatter())
        return issues

    def _missing_frontmatter(self) -> list[Issue]:
        issues: list[Issue] = []
        root = self.markdown.root
        if not root.exists():
            return issues
        for md in root.rglob("*.md"):
            import frontmatter

            post = frontmatter.load(md)
            if not post.metadata:
                issues.append(
                    Issue("error", "frontmatter", "缺少 frontmatter", md.relative_to(root).as_posix())
                )
        return issues

    def require_valid_candidate(self, candidate: KnowledgeCandidate) -> None:
        problems = self.validate_candidate(candidate)
        if problems:
            raise GwyikiValidationError(f"候选知识校验失败: {'; '.join(problems)}")
