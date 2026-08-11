"""OpenAI 兼容 LLM 客户端（懒加载；未配置时不可用，调用方走规则回退）。

PROJECT_PLAN.md 第 5.4 / 64 节：AI 辅助，不是 AI Controlled。
"""

from __future__ import annotations

import json
import logging
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings
from app.core.exceptions import LLMError, LLMNotConfiguredError
from app.llm.providers import detect_provider, resolve_base_url

logger = logging.getLogger("gwyiki.llm")

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """OpenAI Compatible 客户端封装，提供 chat_json 结构化输出。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.llm_cfg = self.settings.llm
        self._client = None

    # ---------- 状态 ----------

    def is_available(self) -> bool:
        """是否配置了可用的 LLM（enabled + api_key + model）。"""
        return self.llm_cfg.is_configured()

    def describe(self) -> str:
        if not self.is_available():
            return "未配置（使用规则回退）"
        provider = detect_provider(self.llm_cfg.base_url)
        return f"{provider} / {self.llm_cfg.model}"

    # ---------- 调用 ----------

    def _get_client(self):
        if self._client is not None:
            return self._client
        if not self.is_available():
            raise LLMNotConfiguredError(
                "LLM 未配置：请在 .env 中设置 LLM_ENABLED=true、LLM_API_KEY、LLM_MODEL（LLM_BASE_URL 可选）"
            )
        from openai import OpenAI

        base_url = resolve_base_url(self.llm_cfg.base_url, detect_provider(self.llm_cfg.base_url))
        self._client = OpenAI(base_url=base_url or None, api_key=self.llm_cfg.api_key)
        return self._client

    def chat_json(self, system: str, user: str, schema: type[T], temperature: float | None = None) -> T | None:
        """请求模型返回 JSON 并校验为 schema。解析失败抛 LLMError。"""
        client = self._get_client()
        kwargs = {"temperature": temperature if temperature is not None else self.llm_cfg.temperature}
        try:
            resp = client.chat.completions.create(
                model=self.llm_cfg.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                response_format={"type": "json_object"},
                **kwargs,
            )
        except Exception as exc:  # noqa: BLE001 - 网络/鉴权等外部错误统一包装
            raise LLMError(f"LLM 调用失败: {exc}") from exc

        raw = (resp.choices[0].message.content or "").strip()
        try:
            data = json.loads(raw)
            return schema.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise LLMError(f"LLM 返回无法解析为 {schema.__name__}: {raw[:200]!r} -> {exc}") from exc

    def chat_json_array(self, system: str, user: str, schema: type[T]) -> list[T] | None:
        """请求模型返回 JSON 数组，逐个元素校验为 schema。"""
        client = self._get_client()
        try:
            resp = client.chat.completions.create(
                model=self.llm_cfg.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                response_format={"type": "json_object"},
                temperature=self.llm_cfg.temperature,
            )
        except Exception as exc:  # noqa: BLE001
            raise LLMError(f"LLM 调用失败: {exc}") from exc

        raw = (resp.choices[0].message.content or "").strip()
        try:
            data = json.loads(raw)
            # 兼容直接返回数组或 {"items": [...]} 两种形态
            if isinstance(data, dict) and "items" in data:
                data = data["items"]
            if not isinstance(data, list):
                raise ValueError("不是数组")
            return [schema.model_validate(item) for item in data]
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            raise LLMError(f"LLM 返回无法解析为 {schema.__name__}[]: {raw[:200]!r} -> {exc}") from exc
