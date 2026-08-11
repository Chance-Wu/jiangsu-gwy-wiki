"""Markdown 知识仓库（Source of Truth，PROJECT_PLAN.md 第 3.1/13 节）。

目录约定：knowledge/<科目>/<路径...>/<标题>.md
- 一个文件原则上对应一个知识点（第 3.4 节）
- Frontmatter 是结构化元数据，正文是知识本体
"""

from __future__ import annotations

import hashlib
import logging
from datetime import date
from pathlib import Path

import frontmatter
import yaml
from jinja2 import Environment, FileSystemLoader

from app.core.config import Settings, get_settings
from app.core.enums import KnowledgeStatus
from app.core.exceptions import KnowledgeNotFoundError
from app.core.text import sanitize_filename, slugify
from app.models.knowledge import Knowledge

logger = logging.getLogger("gwyiki.markdown")


class MarkdownRepository:
    """读写 knowledge/ 下的 Markdown 文件。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.root = self.settings.abs_path(self.settings.knowledge_dir)
        templates_dir = self.settings.abs_path(self.settings.templates_dir)
        env = Environment(loader=FileSystemLoader(str(templates_dir)), autoescape=False)
        self._skeleton = env.get_template("knowledge.md.j2")

    # ---------- 路径 ----------

    def path_for(self, knowledge: Knowledge) -> Path:
        """按分类路径 + 标题计算文件路径。"""
        category = list(knowledge.category) or ["未分类"]
        dirs = [sanitize_filename(part) for part in category]
        return self.root.joinpath(*dirs, f"{sanitize_filename(knowledge.title)}.md")

    def relative(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    # ---------- 读取 ----------

    def get_all(self) -> list[Knowledge]:
        """扫描全部 Markdown 文件并解析。无 frontmatter 的文件跳过。"""
        knowledges: list[Knowledge] = []
        if not self.root.exists():
            return knowledges
        for md_path in sorted(self.root.rglob("*.md")):
            try:
                knowledge = self._parse(md_path)
            except Exception as exc:  # noqa: BLE001 - 单文件损坏不应中断全库
                logger.warning("解析失败，跳过 %s: %s", md_path, exc)
                continue
            if knowledge is not None:
                knowledges.append(knowledge)
        return knowledges

    def get(self, ref: str) -> Knowledge | None:
        """按 slug / 标题 / 相对路径 查找。"""
        ref = ref.strip()
        if not ref:
            return None
        for knowledge in self.get_all():
            if (
                knowledge.id == ref
                or knowledge.title == ref
                or knowledge.file_path == ref
                or knowledge.file_path == f"{ref}.md"
            ):
                return knowledge
        return None

    def _parse(self, md_path: Path) -> Knowledge | None:
        # 用 frontmatter.parse 而非 load：Post 的 content 参数与 frontmatter 的
        # content 字段冲突（python-frontmatter 限制）
        metadata, content = frontmatter.parse(md_path.read_text(encoding="utf-8"))
        if not metadata:
            return None  # 无 frontmatter 的文件不索引（validate 会报告）
        metadata = dict(metadata)
        metadata.setdefault("id", slugify(metadata.get("title", md_path.stem)))
        knowledge = Knowledge.model_validate(metadata)
        knowledge.content = content
        knowledge.file_path = self.relative(md_path)
        return knowledge

    # ---------- 写入 ----------

    def render(self, knowledge: Knowledge) -> str:
        """生成完整 Markdown（frontmatter + 正文）。"""
        if not knowledge.id:
            knowledge.id = slugify(knowledge.title) or "untitled"
        fm = yaml.safe_dump(
            knowledge.to_frontmatter(),
            allow_unicode=True,
            sort_keys=False,
            default_flow_style=False,
        )
        body = (
            knowledge.content.strip()
            if knowledge.content.strip()
            else self._skeleton.render(title=knowledge.title, category_path=knowledge.category_path)
        )
        return f"---\n{fm}---\n\n{body}\n"

    def write(self, knowledge: Knowledge, content: str | None = None) -> Path:
        """写入（或覆盖）知识点文件。content 为 None 时渲染空骨架。"""
        if content is not None:
            knowledge.content = content
        today = date.today().isoformat()
        knowledge.created_at = knowledge.created_at or today
        knowledge.updated_at = today
        if not knowledge.id:
            knowledge.id = self.make_slug(knowledge)
        md_path = self.path_for(knowledge)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(self.render(knowledge), encoding="utf-8")
        logger.info("written knowledge: %s -> %s", knowledge.id, self.relative(md_path))
        return md_path

    def delete(self, ref: str) -> bool:
        """删除知识点文件。返回是否真的删除了文件。"""
        knowledge = self.get(ref)
        if knowledge is None:
            return False
        md_path = self.root / knowledge.file_path
        if md_path.exists():
            md_path.unlink()
            logger.info("deleted knowledge: %s -> %s", knowledge.id, self.relative(md_path))
            return True
        return False

    # ---------- 工具 ----------

    def make_slug(self, knowledge: Knowledge) -> str:
        """生成确定性的层级 slug：<科目>-<路径...>-<标题> 的拼音。"""
        parts = [slugify(p) for p in [*knowledge.category, knowledge.title]]
        slug = "-".join(parts)
        # 与现有知识冲突时追加短哈希，保证唯一
        if self.get(slug) is not None:
            suffix = hashlib.md5(knowledge.title.encode("utf-8")).hexdigest()[:6]
            slug = f"{slug}-{suffix}"
        return slug

    def require(self, ref: str) -> Knowledge:
        knowledge = self.get(ref)
        if knowledge is None:
            raise KnowledgeNotFoundError(f"知识不存在: {ref!r}")
        return knowledge


def count_status(knowledges: list[Knowledge]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for k in knowledges:
        status = k.status.value if isinstance(k.status, KnowledgeStatus) else str(k.status)
        counts[status] = counts.get(status, 0) + 1
    return counts
