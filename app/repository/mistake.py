"""错题 Markdown 仓库（Source of Truth，PROJECT_PLAN.md 第 20 节）。

目录约定：mistakes/<科目>/<id>.md
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import frontmatter
import yaml
from jinja2 import Environment, FileSystemLoader

from app.core.config import Settings, get_settings
from app.core.exceptions import KnowledgeNotFoundError
from app.core.text import sanitize_filename
from app.models.mistake import Mistake

logger = logging.getLogger("gwyiki.mistake")


class MistakeRepository:
    """读写 mistakes/ 下的 Markdown 文件。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.root = self.settings.abs_path(self.settings.mistakes_dir)
        templates_dir = self.settings.abs_path(self.settings.templates_dir)
        env = Environment(loader=FileSystemLoader(str(templates_dir)), autoescape=False)
        self._template = env.get_template("mistake.md.j2")

    # ---------- 路径 ----------

    def path_for(self, mistake: Mistake) -> Path:
        subject = sanitize_filename(mistake.subject or "未分类")
        return self.root / subject / f"{mistake.id}.md"

    def relative(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    # ---------- 读取 ----------

    def get_all(self) -> list[Mistake]:
        mistakes: list[Mistake] = []
        if not self.root.exists():
            return mistakes
        for md_path in sorted(self.root.rglob("*.md")):
            try:
                mistake = self._parse(md_path)
            except Exception as exc:  # noqa: BLE001
                logger.warning("错题解析失败，跳过 %s: %s", md_path, exc)
                continue
            if mistake is not None:
                mistakes.append(mistake)
        return mistakes

    def get(self, ref: str) -> Mistake | None:
        ref = ref.strip()
        if not ref:
            return None
        for mistake in self.get_all():
            if mistake.id == ref or mistake.file_path == ref or mistake.file_path == f"{ref}.md":
                return mistake
        return None

    def _parse(self, md_path: Path) -> Mistake | None:
        metadata, _ = frontmatter.parse(md_path.read_text(encoding="utf-8"))
        if not metadata:
            return None
        mistake = Mistake.model_validate(dict(metadata))
        mistake.file_path = self.relative(md_path)
        return mistake

    # ---------- 写入 ----------

    def next_id(self) -> str:
        """生成错题 id：ms-YYYYMMDD-NNN。"""
        from app.collector.base import InboxStore

        seq = InboxStore(self.settings).next_event_id()
        return f"ms-{seq}"

    def render(self, mistake: Mistake) -> str:
        fm = yaml.safe_dump(
            mistake.to_frontmatter(),
            allow_unicode=True,
            sort_keys=False,
            default_flow_style=False,
        )
        body = self._template.render(m=mistake)
        return f"---\n{fm}---\n\n{body}\n"

    def write(self, mistake: Mistake) -> Path:
        if not mistake.id:
            mistake.id = self.next_id()
        today = date.today().isoformat()
        mistake.created_at = mistake.created_at or today
        mistake.updated_at = today
        md_path = self.path_for(mistake)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(self.render(mistake), encoding="utf-8")
        logger.info("written mistake: %s -> %s", mistake.id, self.relative(md_path))
        return md_path

    def require(self, ref: str) -> Mistake:
        mistake = self.get(ref)
        if mistake is None:
            raise KnowledgeNotFoundError(f"错题不存在: {ref!r}")
        return mistake
