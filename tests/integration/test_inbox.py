"""集成测试：Inbox → 提取 → 入库（第 72 节闭环），含 Mock LLM。"""

from __future__ import annotations

from app.collector.base import InboxStore
from app.core.enums import EventSource, EventStatus, EventType
from app.llm.schemas import KnowledgeCandidateLLM
from app.models.event import KnowledgeEvent
from app.services.knowledge import KnowledgeService
from app.services.sync import InboxService


def _write_event(settings, content: str) -> str:
    store = InboxStore(settings)
    event = KnowledgeEvent(source=EventSource.CODEX, event_type=EventType.SESSION_END, content=content)
    return store.write(event).stem


def test_inbox_process_rule_fallback(settings):
    """离线规则提取：对话 → Inbox → 候选 → Markdown。"""
    event_id = _write_event(
        settings,
        "增长率\n\n增长率 = 增长量 / 基期量，表示本期相对上期的增长幅度。\n\n"
        "增长量\n\n增长量 = 现期量 - 基期量。",
    )
    service = KnowledgeService(settings)
    report = InboxService(settings, service).process()

    assert report.total == 1
    assert report.processed == 1
    assert report.created >= 2  # 增长率 + 增长量

    # 事件状态更新
    store = InboxStore(settings)
    assert store.list(EventStatus.PROCESSED)
    assert store.pending() == []

    # 知识已落盘（Markdown Source of Truth）
    knowledge = service.get("增长率")
    assert knowledge is not None
    assert knowledge.category == ["行测", "资料分析", "增长"]  # 自动分类


def test_inbox_process_duplicate_skip(settings):
    service = KnowledgeService(settings)
    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"])
    # 规则提取按段落切分：单个段落只产出一个候选，与已有「增长率」重复
    event_id = _write_event(settings, "增长率")
    report = InboxService(settings, service).process()
    assert report.created == 0
    assert report.duplicates == 1


class FakeLLM:
    """Mock LLM：返回固定候选（第 60 节 E2E 的 LLM Mock）。"""

    def __init__(self, candidates: list[KnowledgeCandidateLLM]) -> None:
        self.candidates = candidates

    def is_available(self) -> bool:
        return True

    def chat_json_array(self, system, user, schema):  # noqa: ANN001
        return self.candidates

    def chat_json(self, system, user, schema):  # noqa: ANN001
        return None


def test_inbox_process_with_llm(settings):
    """Mock LLM 提取路径。"""
    service = KnowledgeService(settings)
    fake = FakeLLM(
        [
            KnowledgeCandidateLLM(
                title="混合增长率",
                category=["行测", "资料分析"],
                type="concept",
                summary="混合增长率介于部分增长率之间",
                core_points=["口诀：居中但不正中"],
                related_knowledge=["增长率"],
                confidence=0.95,
            )
        ]
    )
    service.llm = fake
    service.classifier.llm = fake

    _write_event(settings, "请解释混合增长率。")
    report = InboxService(settings, service).process()
    assert report.created == 1
    knowledge = service.get("混合增长率")
    assert knowledge is not None
    assert knowledge.category == ["行测", "资料分析"]
    assert "混合增长率" in knowledge.content
    assert knowledge.status.value == "candidate"  # AI 产出一律 candidate（第 15/16 节）
