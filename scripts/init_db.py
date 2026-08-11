#!/usr/bin/env python3
"""初始化数据库（等价于 gwyiki init 的数据库部分）。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.repository.sqlite import SqliteRepository  # noqa: E402


def main() -> None:
    db = SqliteRepository()
    print(f"数据库已初始化: {db.db_path}")
    print(f"FTS5 全文搜索: {'可用' if db.fts_available() else '不可用（LIKE 回退）'}")


if __name__ == "__main__":
    main()
