"""分类模型（PROJECT_PLAN.md 第 7-11 节）。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    """分类树中的一个节点。

    path 为从一级分类到当前节点的完整路径，例如 ("行测", "资料分析", "增长")。
    """

    name: str
    path: tuple[str, ...]
    level: int
    subject: str
    description: str = ""

    @property
    def path_str(self) -> str:
        return "/".join(self.path)

    @property
    def parent_path(self) -> tuple[str, ...] | None:
        return self.path[:-1] if len(self.path) > 1 else None
