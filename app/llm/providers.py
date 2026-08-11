"""提供商注册表（第 5.4 节）：OpenAI / DeepSeek / GLM / Qwen 及其兼容接口。"""

from __future__ import annotations

PROVIDERS: dict[str, dict[str, str]] = {
    "openai": {"name": "OpenAI", "base_url": "https://api.openai.com/v1"},
    "deepseek": {"name": "DeepSeek", "base_url": "https://api.deepseek.com/v1"},
    "glm": {"name": "GLM(智谱)", "base_url": "https://open.bigmodel.cn/api/paas/v4"},
    "qwen": {"name": "Qwen(通义)", "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1"},
}

DEFAULT_MODELS: dict[str, str] = {
    "openai": "gpt-4o-mini",
    "deepseek": "deepseek-chat",
    "glm": "glm-4-flash",
    "qwen": "qwen-plus",
}


def detect_provider(base_url: str) -> str:
    """根据 base_url 识别提供商。"""
    for name, cfg in PROVIDERS.items():
        if base_url and cfg["base_url"] in base_url:
            return name
    return "openai-compatible"


def resolve_base_url(base_url: str, provider: str | None = None) -> str:
    """未填 base_url 时按提供商补默认值。"""
    if base_url:
        return base_url
    name = provider or "openai-compatible"
    return PROVIDERS.get(name, {}).get("base_url", "")


def default_model(provider: str) -> str:
    return DEFAULT_MODELS.get(provider, "")
