"""领域异常定义。"""

from __future__ import annotations


class GwyikiError(Exception):
    """项目基础异常。"""


class ConfigError(GwyikiError):
    """配置错误。"""


class TaxonomyError(GwyikiError):
    """分类体系错误（分类不存在 / YAML 解析失败等）。"""


class KnowledgeNotFoundError(GwyikiError):
    """知识点不存在。"""


class DuplicateKnowledgeError(GwyikiError):
    """重复知识点（添加时检测到高度相似的知识）。"""


class GwyikiValidationError(GwyikiError):
    """知识/候选校验失败。"""


class LLMNotConfiguredError(GwyikiError):
    """LLM 未配置，但当前操作依赖 LLM。"""


class LLMError(GwyikiError):
    """LLM 调用失败。"""


class InboxError(GwyikiError):
    """Inbox 事件处理错误。"""


class PermissionDeniedError(GwyikiError):
    """权限不足（第 64 节）。"""
