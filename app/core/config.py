"""项目配置（PROJECT_PLAN.md 第 62 节）。

配置优先级：环境变量 / .env > config/config.yaml > 内置默认值。
路径均相对项目根目录（含 pyproject.toml 的目录）解析。
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from app.core.exceptions import ConfigError

_ENV_LLM_KEYS = {
    "LLM_ENABLED": "enabled",
    "LLM_BASE_URL": "base_url",
    "LLM_API_KEY": "api_key",
    "LLM_MODEL": "model",
    "LLM_TEMPERATURE": "temperature",
}

_DEFAULT_CONFIG = {
    "app": {"name": "jiangsu-gwy-wiki", "log_level": "INFO"},
    "paths": {
        "knowledge_dir": "knowledge",
        "questions_dir": "questions",
        "mistakes_dir": "mistakes",
        "taxonomy_dir": "taxonomy",
        "sources_dir": "sources",
        "inbox_dir": "sources/inbox",
        "graph_dir": "graph",
        "data_dir": "data",
        "templates_dir": "templates",
        "logs_dir": "logs",
    },
    "llm": {"enabled": False, "base_url": "", "model": "", "temperature": 0.1},
}


class LlmConfig(BaseModel):
    """LLM 配置（OpenAI 兼容接口，第 5.4 节）。"""

    enabled: bool = False
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)

    def is_configured(self) -> bool:
        """是否具备可用的 LLM 配置（不依赖网络探测）。"""
        return bool(self.enabled and self.api_key and self.model)


class Settings(BaseModel):
    app_name: str = "jiangsu-gwy-wiki"
    log_level: str = "INFO"

    knowledge_dir: Path = Path("knowledge")
    questions_dir: Path = Path("questions")
    mistakes_dir: Path = Path("mistakes")
    taxonomy_dir: Path = Path("taxonomy")
    sources_dir: Path = Path("sources")
    inbox_dir: Path = Path("sources/inbox")
    graph_dir: Path = Path("graph")
    data_dir: Path = Path("data")
    templates_dir: Path = Path("templates")
    logs_dir: Path = Path("logs")

    llm: LlmConfig = LlmConfig()

    @property
    def root(self) -> Path:
        return _project_root()

    def abs_path(self, rel: str | Path) -> Path:
        """把相对项目根目录的路径解析为绝对路径。"""
        p = Path(rel)
        return p if p.is_absolute() else (self.root / p)

    def _abs(self, p: Path) -> Path:
        return p if p.is_absolute() else (self.root / p)

    @property
    def db_path(self) -> Path:
        return self._abs(self.data_dir) / "knowledge.db"

    @property
    def graph_json_path(self) -> Path:
        return self._abs(self.graph_dir) / "knowledge.json"

    @property
    def graphml_path(self) -> Path:
        return self._abs(self.graph_dir) / "knowledge.graphml"

    @property
    def taxonomy_file(self) -> Path:
        return self._abs(self.taxonomy_dir) / "taxonomy.yaml"

    @property
    def config_dir(self) -> Path:
        return self.root / "config"

    @property
    def config_yaml(self) -> Path:
        return self.config_dir / "config.yaml"

    @property
    def llm_yaml(self) -> Path:
        return self.config_dir / "llm.yaml"


@lru_cache(maxsize=1)
def _project_root() -> Path:
    """从当前目录向上查找项目根（包含 pyproject.toml 的目录）。"""
    cur = Path.cwd().resolve()
    for candidate in [cur, *cur.parents]:
        if (candidate / "pyproject.toml").exists():
            return candidate
    # 找不到标记文件时退回到调用方所在目录，保证在任意位置可用
    return cur


def _load_dotenv(path: Path) -> dict[str, str]:
    """极简 .env 解析：key=value，支持 export 前缀与引号，不覆盖已有环境变量。"""
    result: dict[str, str] = {}
    if not path.exists():
        return result
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = line.removeprefix("export ").strip()
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            result[key] = value
    return result


def _merged_llm(yaml_llm: dict) -> dict:
    """合并 YAML 与 .env/环境变量中的 LLM 配置（环境变量优先）。"""
    merged = {**_DEFAULT_CONFIG["llm"], **yaml_llm}
    env_values = _load_dotenv(_project_root() / ".env")
    for env_key, field in _ENV_LLM_KEYS.items():
        value = env_values.get(env_key) or os.environ.get(env_key)
        if value is None:
            continue
        if field == "temperature":
            merged[field] = float(value)
        elif field == "enabled":
            merged[field] = value.strip().lower() in {"1", "true", "yes", "on"}
        else:
            merged[field] = value.strip()
    return merged


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """加载项目配置（缓存，进程内只加载一次）。"""
    root = _project_root()
    yaml_config: dict = dict(_DEFAULT_CONFIG)
    config_yaml = root / "config" / "config.yaml"
    if not config_yaml.exists():
        _write_default_config(config_yaml)
    else:
        try:
            loaded = yaml.safe_load(config_yaml.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:  # pragma: no cover
            raise ConfigError(f"解析配置文件失败: {config_yaml} -> {exc}") from exc
        _deep_merge(yaml_config, loaded)

    paths = yaml_config.get("paths", {})
    app_cfg = yaml_config.get("app", {})
    llm_raw = _merged_llm(yaml_config.get("llm", {}))

    try:
        settings = Settings(
            app_name=app_cfg.get("name", _DEFAULT_CONFIG["app"]["name"]),
            log_level=str(app_cfg.get("log_level", "INFO")).upper(),
            knowledge_dir=Path(paths.get("knowledge_dir", "knowledge")),
            questions_dir=Path(paths.get("questions_dir", "questions")),
            mistakes_dir=Path(paths.get("mistakes_dir", "mistakes")),
            taxonomy_dir=Path(paths.get("taxonomy_dir", "taxonomy")),
            sources_dir=Path(paths.get("sources_dir", "sources")),
            inbox_dir=Path(paths.get("inbox_dir", "sources/inbox")),
            graph_dir=Path(paths.get("graph_dir", "graph")),
            data_dir=Path(paths.get("data_dir", "data")),
            templates_dir=Path(paths.get("templates_dir", "templates")),
            logs_dir=Path(paths.get("logs_dir", "logs")),
            llm=LlmConfig(**llm_raw),
        )
    except Exception as exc:  # pragma: no cover
        raise ConfigError(f"配置字段非法: {exc}") from exc
    return settings


def _write_default_config(path: Path) -> None:
    """项目未初始化时写入默认 config.yaml。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {
        "app": {"name": "jiangsu-gwy-wiki", "log_level": "INFO"},
        "paths": _DEFAULT_CONFIG["paths"],
        "llm": _DEFAULT_CONFIG["llm"],
    }
    path.write_text(
        yaml.safe_dump(body, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


def _deep_merge(base: dict, override: dict) -> None:
    """递归合并 override 到 base。"""
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
