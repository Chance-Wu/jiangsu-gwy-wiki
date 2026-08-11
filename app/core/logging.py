"""统一日志（PROJECT_PLAN.md 第 61 节）。

logs/
├── app.log       主程序
├── hook.log      Codex / ZCode Hook
├── extractor.log 知识提取管道
└── error.log     错误汇总
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.core.config import get_settings

_LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_loggers: dict[str, logging.Logger] = {}


def _file_handler(path: Path, level: int) -> RotatingFileHandler:
    handler = RotatingFileHandler(
        path, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))
    return handler


def _console_handler(level: int) -> logging.StreamHandler:
    handler = logging.StreamHandler()
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))
    return handler


def get_logger(name: str) -> logging.Logger:
    """获取（并缓存）一个写往 logs/app.log 的命名 Logger。"""
    if name in _loggers:
        return _loggers[name]
    settings = get_settings()
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    level = getattr(logging, settings.log_level, logging.INFO)

    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not logger.handlers:
        logger.addHandler(_file_handler(settings.logs_dir / "app.log", level))
        logger.addHandler(_console_handler(logging.WARNING))
    _loggers[name] = logger
    return logger


def get_hook_logger() -> logging.Logger:
    """Hook 专用 Logger（logs/hook.log）。"""
    return _get_special_logger("gwyiki.hook", "hook.log")


def get_extractor_logger() -> logging.Logger:
    """提取管道专用 Logger（logs/extractor.log）。"""
    return _get_special_logger("gwyiki.extractor", "extractor.log")


def get_error_logger() -> logging.Logger:
    """错误汇总 Logger（logs/error.log）。"""
    return _get_special_logger("gwyiki.error", "error.log")


def _get_special_logger(name: str, filename: str) -> logging.Logger:
    if name in _loggers:
        return _loggers[name]
    settings = get_settings()
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    level = getattr(logging, settings.log_level, logging.INFO)

    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not logger.handlers:
        logger.addHandler(_file_handler(settings.logs_dir / filename, level))
        logger.addHandler(_file_handler(settings.logs_dir / "error.log", logging.ERROR))
        logger.addHandler(_console_handler(logging.ERROR))
    _loggers[name] = logger
    return logger
