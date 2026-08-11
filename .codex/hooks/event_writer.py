"""Hook 事件写入器（PROJECT_PLAN.md 第 23 节）。

所有 Codex / ZCode Hook 脚本共用此逻辑：读取 stdin 的 JSON payload，
转换为 KnowledgeEvent 写入 sources/inbox/。Hook 只做采集，不做任何分析。
"""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path

# 项目根目录：基于脚本文件位置绝对定位，与进程 cwd 无关
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Hook 由外部进程拉起，cwd 可能是任意目录。
# 一切路径解析（config、inbox、logs）都依赖项目根，这里先切过去。
os.chdir(PROJECT_ROOT)


def _setup_logging() -> logging.Logger:
    logger = logging.getLogger("gwyiki.hook")
    if not logger.handlers:
        handler = logging.FileHandler(
            PROJECT_ROOT / "logs" / "hook.log",
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


logger = _setup_logging()


def write_event(payload: dict, source: str = "codex") -> None:
    """把 payload 写入 inbox。任何异常都不应中断 Hook（exit 0）。"""
    try:
        sys.path.insert(0, str(PROJECT_ROOT))
        from app.collector.base import InboxStore
        from app.collector.codex import codex_event
        from app.collector.zcode import zcode_event

        converter = codex_event if source == "codex" else zcode_event
        event = converter(payload)
        if event is None:
            logger.warning("payload 无法识别: %s", str(payload)[:200])
            return
        InboxStore().write(event)
        logger.info("event written: %s (%s)", event.event_id, event.event_type.value)
    except Exception as exc:  # noqa: BLE001 - Hook 必须保证 exit 0
        logger.exception("写入事件失败: %s", exc)


def read_payload() -> dict:
    """从 stdin 读取 Hook payload（JSON），失败返回空 dict。"""
    try:
        raw = sys.stdin.read()
        return json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        logger.warning("stdin 不是合法 JSON")
        return {}


def main(source: str = "codex") -> None:
    payload = read_payload()
    # 启动日志：只要 Hook 被触发（即使 payload 无法识别）都会留痕，便于排查
    logger.info(
        "hook fired: source=%s, event=%r, payload_keys=%s",
        source,
        payload.get("hook_event_name") or payload.get("event") or "?",
        sorted(payload.keys()),
    )
    write_event(payload, source=source)
    sys.exit(0)


if __name__ == "__main__":
    main()
