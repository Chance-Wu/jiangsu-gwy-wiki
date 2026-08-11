#!/usr/bin/env python3
"""重建图谱（等价于 gwyiki graph build）。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.graph import GraphService  # noqa: E402


def main() -> None:
    graph = GraphService().build()
    print(f"图谱已导出: {graph.number_of_nodes()} 节点 / {graph.number_of_edges()} 边")


if __name__ == "__main__":
    main()
