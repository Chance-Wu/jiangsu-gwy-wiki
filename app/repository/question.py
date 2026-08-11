"""题目 Markdown 仓库（Source of Truth，PROJECT_PLAN.md 第 19 节）。

目录约定：questions/<科目>/<模块>/<年份>/NNN.md
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import frontmatter
import yaml
from jinja2 import Environment, FileSystemLoader

from app.core.config import Settings, get_settings
from app.core.exceptions import GwyikiValidationError, KnowledgeNotFoundError
from app.core.text import sanitize_filename
from app.models.question import Question

logger = logging.getLogger("gwyiki.question")


class QuestionRepository:
    """读写 questions/ 下的 Markdown 文件。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.root = self.settings.abs_path(self.settings.questions_dir)
        templates_dir = self.settings.abs_path(self.settings.templates_dir)
        env = Environment(loader=FileSystemLoader(str(templates_dir)), autoescape=False)
        self._template = env.get_template("question.md.j2")

    # ---------- 路径 ----------

    def path_for(self, question: Question) -> Path:
        """questions/<科目>/<模块>/<年份>/<NNN>.md"""
        subject = sanitize_filename(question.subject or "未分类")
        module = sanitize_filename(question.module) if question.module else ""
        year = str(question.year) if question.year else "unknown"
        stem = f"{int(question.id.split('-')[-1]):03d}" if question.id else "000"
        parts = [subject, module, year] if module else [subject, year]
        return self.root.joinpath(*parts, f"{stem}.md")

    def relative(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    # ---------- 读取 ----------

    def get_all(self) -> list[Question]:
        questions: list[Question] = []
        if not self.root.exists():
            return questions
        for md_path in sorted(self.root.rglob("*.md")):
            try:
                question = self._parse(md_path)
            except Exception as exc:  # noqa: BLE001
                logger.warning("题目解析失败，跳过 %s: %s", md_path, exc)
                continue
            if question is not None:
                questions.append(question)
        return questions

    def get(self, ref: str) -> Question | None:
        ref = ref.strip()
        if not ref:
            return None
        for question in self.get_all():
            if question.id == ref or question.file_path == ref or question.file_path == f"{ref}.md":
                return question
        return None

    def _parse(self, md_path: Path) -> Question | None:
        # 用 frontmatter.parse 而非 load：Post 的 content 参数与 frontmatter 的
        # content 字段冲突（python-frontmatter 限制）
        metadata, _ = frontmatter.parse(md_path.read_text(encoding="utf-8"))
        if not metadata:
            return None
        question = Question.model_validate(dict(metadata))
        question.file_path = self.relative(md_path)
        return question

    # ---------- 写入 ----------

    def next_id(self, year: int | None = None) -> str:
        """生成题目 id：q<年份>-<NNN>（该年份目录内序号递增）。

        题目分布在 questions/<科目>/<模块>/<年份>/ 下，需递归扫描
        父目录名为年份的所有文件。
        """
        year = year or date.today().year
        seq = 0
        for md in self.root.rglob("*.md"):
            if md.parent.name == str(year):
                try:
                    seq = max(seq, int(md.stem))
                except ValueError:
                    continue
        return f"q{year}-{seq + 1:03d}"

    def render(self, question: Question) -> str:
        fm = yaml.safe_dump(
            question.to_frontmatter(),
            allow_unicode=True,
            sort_keys=False,
            default_flow_style=False,
        )
        body = self._template.render(q=question)
        return f"---\n{fm}---\n\n{body}\n"

    def write(self, question: Question) -> Path:
        if not question.id:
            question.id = self.next_id(question.year)
        today = date.today().isoformat()
        question.created_at = question.created_at or today
        question.updated_at = today
        md_path = self.path_for(question)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(self.render(question), encoding="utf-8")
        logger.info("written question: %s -> %s", question.id, self.relative(md_path))
        return md_path

    def require(self, ref: str) -> Question:
        question = self.get(ref)
        if question is None:
            raise KnowledgeNotFoundError(f"题目不存在: {ref!r}")
        return question

    def ensure_content(self, question: Question) -> None:
        if not question.content.strip():
            raise GwyikiValidationError("题目题干不能为空")
