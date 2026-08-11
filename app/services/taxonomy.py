"""分类体系加载器（PROJECT_PLAN.md 第 7-11 节）。

taxonomy.yaml 是注册表，各科目 YAML 是分类树。
分类树保持稳定：AI 只能建议新增，不能修改顶层（第 3.5 节）。
"""

from __future__ import annotations

import yaml

from app.core.config import Settings, get_settings
from app.core.exceptions import TaxonomyError
from app.models.category import Category


class TaxonomyStore:
    """加载并查询分类树。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.categories: list[Category] = []
        self._by_path: dict[str, Category] = {}
        self.reload()

    # ---------- 加载 ----------

    def reload(self) -> None:
        registry_path = self.settings.abs_path(self.settings.taxonomy_file)
        if not registry_path.exists():
            raise TaxonomyError(f"分类注册表不存在: {registry_path}")
        try:
            registry = yaml.safe_load(registry_path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            raise TaxonomyError(f"解析分类注册表失败: {exc}") from exc

        subjects = registry.get("subjects", {})
        if not isinstance(subjects, dict) or not subjects:
            raise TaxonomyError("分类注册表中缺少 subjects 字段")

        categories: list[Category] = []
        for subject, info in subjects.items():
            file_name = info.get("file", f"{subject}.yaml") if isinstance(info, dict) else f"{subject}.yaml"
            description = info.get("description", "") if isinstance(info, dict) else ""
            categories.extend(self._load_subject(subject, file_name, description))
        self.categories = categories
        self._by_path = {c.path_str: c for c in categories}

    def _load_subject(self, subject: str, file_name: str, description: str) -> list[Category]:
        path = self.settings.abs_path(self.settings.taxonomy_dir) / file_name
        if not path.exists():
            raise TaxonomyError(f"科目分类文件不存在: {path}")
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            raise TaxonomyError(f"解析分类文件失败: {path} -> {exc}") from exc

        tree = data.get("tree", {})
        root = Category(
            name=subject,
            path=(subject,),
            level=1,
            subject=subject,
            description=description,
        )
        result = [root]
        result.extend(self._walk(tree or {}, prefix=(subject,), subject=subject))
        return result

    def _walk(self, node: dict, prefix: tuple[str, ...], subject: str) -> list[Category]:
        result: list[Category] = []
        for name, children in node.items():
            if not isinstance(name, str) or not name.strip():
                continue
            path = (*prefix, name)
            result.append(Category(name=name, path=path, level=len(path), subject=subject))
            if isinstance(children, dict):
                result.extend(self._walk(children, path, subject))
        return result

    # ---------- 查询 ----------

    @property
    def subjects(self) -> list[str]:
        return [c.name for c in self.categories if c.level == 1]

    def get(self, path: str | tuple[str, ...]) -> Category | None:
        if isinstance(path, (tuple, list)):
            path = "/".join(path)
        return self._by_path.get(path)

    def is_valid_path(self, path: str | tuple[str, ...]) -> bool:
        return self.get(path) is not None

    def children(self, path: str | tuple[str, ...]) -> list[Category]:
        parent = self.get(path)
        if parent is None:
            return []
        return [c for c in self.categories if c.parent_path == parent.path]

    def descendants(self, path: str | tuple[str, ...]) -> list[Category]:
        prefix = "/".join(path) if isinstance(path, (tuple, list)) else path
        return [c for c in self.categories if c.path_str.startswith(prefix + "/")]

    def resolve(self, parts: list[str]) -> Category | None:
        """按分类名列表解析，找不到时逐级缩短（前缀匹配）。"""
        for length in range(len(parts), 0, -1):
            cat = self.get("/".join(parts[:length]))
            if cat is not None:
                return cat
        return None
