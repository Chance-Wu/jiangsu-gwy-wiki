"""配置测试（第 62 节）。"""

from __future__ import annotations

from app.core.config import Settings
from app.core.exceptions import ConfigError


def test_default_settings():
    settings = Settings()
    assert settings.llm.is_configured() is False
    assert settings.db_path.name == "knowledge.db"
    assert settings.taxonomy_file.name == "taxonomy.yaml"


def test_abs_path_resolution(settings):
    # 绝对路径原样返回
    assert settings.abs_path(settings.data_dir) == settings.data_dir
    # 相对路径基于项目根解析（默认 Settings 指向真实项目根）
    default = Settings()
    assert default.abs_path("data") == default.root / "data"


def test_llm_disabled_by_default(settings):
    assert settings.llm.enabled is False
    assert settings.llm.is_configured() is False


def test_llm_enabled_configuration():
    settings = Settings(llm={"enabled": True, "api_key": "sk-test", "model": "deepseek-chat"})
    assert settings.llm.is_configured() is True
    settings2 = Settings(llm={"enabled": True, "api_key": "", "model": "x"})
    assert settings2.llm.is_configured() is False
