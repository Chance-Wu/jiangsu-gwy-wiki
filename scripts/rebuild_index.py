#!/usr/bin/env python3
"""重建索引（等价于 gwyiki rebuild）。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.knowledge import KnowledgeService  # noqa: E402


def main() -> None:
    KnowledgeService().rebuild()
    print("SQLite 索引与图谱已重建")


if __name__ == "__main__":
    main()
