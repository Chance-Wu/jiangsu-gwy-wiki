#!/usr/bin/env python3
"""知识库质量检查（等价于 gwyiki validate）。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.knowledge import KnowledgeService  # noqa: E402


def main() -> None:
    issues = KnowledgeService().validate_all()
    for issue in issues:
        print(f"{issue.severity:7s} [{issue.category}] {issue.message} ({issue.ref})")
    errors = [i for i in issues if i.severity == "error"]
    print(f"\n共 {len(issues)} 个问题：错误 {len(errors)}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
