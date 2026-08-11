#!/usr/bin/env python3
"""数据库迁移脚手架（V1 预留，当前直接重建索引即可完成迁移）。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.knowledge import KnowledgeService  # noqa: E402


def main() -> None:
    print("当前版本无 schema 迁移需求；执行全量重建保持索引一致。")
    KnowledgeService().rebuild()
    print("完成。")


if __name__ == "__main__":
    main()
