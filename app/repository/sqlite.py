"""SQLite 索引仓库（PROJECT_PLAN.md 第 49-56 节）。

Markdown 是 Source of Truth，本仓库只是可重建的索引：
删除 data/knowledge.db 后执行 `gwyiki rebuild` 即可恢复（第 68/76 节 I）。
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine, event as sa_event, or_, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.enums import EventStatus
from app.models.category import Category
from app.models.db import (
    Base,
    CategoryORM,
    EventORM,
    KnowledgeORM,
    KnowledgeRelationORM,
    MistakeORM,
    QuestionORM,
    ReviewRecordORM,
    TagORM,
)
from app.models.event import KnowledgeEvent
from app.models.knowledge import Knowledge
from app.models.mistake import Mistake
from app.models.question import Question
from app.models.relation import KnowledgeRelation
from app.models.review import ReviewRecord

logger = logging.getLogger("gwyiki.sqlite")

_FTS_TABLE = "knowledge_fts"
_FTS_SCHEMA = (
    "CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5("
    "slug, title, summary, content, category_path, tags, tokenize='unicode61')"
)


class SqliteRepository:
    """SQLite 索引：全量重建（rebuild_index）是主要写入路径。"""

    def __init__(self, settings: Settings | None = None, db_path: str | Path | None = None) -> None:
        self.settings = settings or get_settings()
        self.db_path = Path(db_path) if db_path else self.settings.db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(
            f"sqlite:///{self.db_path}",
            connect_args={"check_same_thread": False},
        )
        self._fts_available: bool | None = None

        @sa_event.listens_for(self.engine, "connect")
        def _enable_foreign_keys(dbapi_connection, _record):  # noqa: ANN001
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        self.init_schema()

    # ---------- 建表 ----------

    def init_schema(self) -> None:
        Base.metadata.create_all(self.engine)
        with self.engine.begin() as conn:
            try:
                conn.execute(text(_FTS_SCHEMA))
                self._fts_available = True
            except OperationalError:  # pragma: no cover - 极老 SQLite 无 FTS5
                self._fts_available = False
                logger.warning("SQLite 不支持 FTS5，搜索将回退为 LIKE")

    def fts_available(self) -> bool:
        return bool(self._fts_available)

    # ---------- 全量重建（第 56/68 节） ----------

    def rebuild_index(
        self,
        categories: list[Category],
        knowledges: list[Knowledge],
        questions: list[Question] | None = None,
        mistakes: list[Mistake] | None = None,
        events: list[KnowledgeEvent] | None = None,
    ) -> None:
        """从 Markdown（+Inbox）全量重建索引。幂等，可随时重复执行。"""
        questions = questions or []
        mistakes = mistakes or []
        events = events or []
        # 释放连接池：外部可能已删除/替换数据库文件（第 68 节恢复流程）
        self.engine.dispose()
        with self.engine.begin() as conn:
            Base.metadata.drop_all(conn)
            Base.metadata.create_all(conn)
            if self._fts_available:
                conn.execute(text(f"DROP TABLE IF EXISTS {_FTS_TABLE}"))
                conn.execute(text(_FTS_SCHEMA))

        fts_rows: list[tuple[int, str, str, str, str, str, str]] = []
        with Session(self.engine) as session, session.begin():
            for cat in categories:
                session.add(
                    CategoryORM(
                        name=cat.name,
                        path=cat.path_str,
                        level=cat.level,
                        subject=cat.subject,
                        description=cat.description,
                    )
                )
            session.flush()
            path_to_id = {orm.path: orm.id for orm in session.query(CategoryORM).all()}

            tag_cache: dict[str, TagORM] = {}
            slug_to_id: dict[str, int] = {}
            title_to_id: dict[str, int] = {}
            today = datetime.now().isoformat(timespec="seconds")

            for k in knowledges:
                cat_id = path_to_id.get(k.category_path)
                orm = KnowledgeORM(
                    slug=k.id,
                    title=k.title,
                    type=k.type.value,
                    summary=k.summary,
                    category_id=cat_id,
                    difficulty=k.difficulty,
                    importance=k.importance,
                    status=k.status.value,
                    verified=k.verified,
                    confidence=k.confidence,
                    file_path=k.file_path,
                    source=k.source,
                    created_at=k.created_at,
                    updated_at=k.updated_at,
                )
                for tag_name in k.tags:
                    tag = tag_cache.get(tag_name)
                    if tag is None:
                        tag = session.query(TagORM).filter_by(name=tag_name).first() or TagORM(name=tag_name)
                        session.add(tag)
                        tag_cache[tag_name] = tag
                    orm.tags.append(tag)
                session.add(orm)
                session.flush()
                slug_to_id[k.id] = orm.id
                title_to_id[k.title] = orm.id
                fts_rows.append(
                    (
                        orm.id,
                        k.id,
                        k.title,
                        k.summary,
                        k.content or "",
                        k.category_path,
                        " ".join(k.tags),
                    )
                )

            # 关系：related（默认类型） + relations（显式类型化），第 17 节
            # 目标以 slug 或标题引用，均需解析为库内知识 id
            seen: set[tuple[int, int, str]] = set()
            for k in knowledges:
                source_id = slug_to_id[k.id]
                for ref in k.related:
                    self._add_relation_row(
                        session, seen, source_id, slug_to_id, title_to_id, ref, "related", 1.0, today
                    )
                for rel in k.relations:
                    self._add_relation_row(
                        session,
                        seen,
                        source_id,
                        slug_to_id,
                        title_to_id,
                        rel.target,
                        rel.type.value,
                        rel.confidence,
                        today,
                    )

            for ev in events:
                session.add(
                    EventORM(
                        event_id=ev.event_id,
                        source=ev.source.value,
                        event_type=ev.event_type.value,
                        session_id=ev.session_id,
                        content=ev.content,
                        status=ev.status.value,
                        created_at=ev.timestamp,
                    )
                )

            # 题目索引（第 52 节）
            import json as _json

            for q in questions:
                session.add(
                    QuestionORM(
                        qid=q.id,
                        year=q.year,
                        province=q.province,
                        subject=q.subject,
                        module=q.module,
                        category_id=path_to_id.get(q.category_path),
                        question_type=q.question_type.value,
                        difficulty=q.difficulty,
                        content=q.content,
                        answer=q.answer,
                        analysis=q.analysis,
                        source=q.source,
                        knowledge=_json.dumps(q.knowledge, ensure_ascii=False),
                        file_path=q.file_path,
                        created_at=q.created_at,
                        updated_at=q.updated_at,
                    )
                )

            # 错题索引（第 53 节）
            for m in mistakes:
                session.add(
                    MistakeORM(
                        mid=m.id,
                        question_id=m.question_id,
                        knowledge_id=m.knowledge_id,
                        mistake_type=m.mistake_type.value,
                        reason=m.reason,
                        correction=m.correction,
                        review_count=m.review_count,
                        resolved=m.resolved,
                        subject=m.subject,
                        file_path=m.file_path,
                        created_at=m.created_at,
                        updated_at=m.updated_at,
                    )
                )

        if self._fts_available and fts_rows:
            with self.engine.begin() as conn:
                conn.execute(
                    text(
                        f"INSERT INTO {_FTS_TABLE}"
                        "(rowid, slug, title, summary, content, category_path, tags) "
                        "VALUES (:rowid, :slug, :title, :summary, :content, :category_path, :tags)"
                    ),
                    [
                        {
                            "rowid": r[0],
                            "slug": r[1],
                            "title": r[2],
                            "summary": r[3],
                            "content": r[4],
                            "category_path": r[5],
                            "tags": r[6],
                        }
                        for r in fts_rows
                    ],
                )
        logger.info(
            "rebuilt index: %d knowledge, %d categories, %d relations, %d questions, %d mistakes, %d events",
            len(knowledges),
            len(categories),
            len(seen),
            len(questions),
            len(mistakes),
            len(events),
        )

    @staticmethod
    def _add_relation_row(
        session: Session,
        seen: set[tuple[int, int, str]],
        source_id: int,
        slug_to_id: dict[str, int],
        title_to_id: dict[str, int],
        ref: str,
        relation_type: str,
        confidence: float,
        created_at: str,
    ) -> None:
        target_id = slug_to_id.get(ref) or title_to_id.get(ref)
        if target_id is None:
            return  # 目标不存在的关系跳过（validate 会报告无效链接）
        key = (source_id, target_id, relation_type)
        if key in seen:
            return
        seen.add(key)
        session.add(
            KnowledgeRelationORM(
                source_id=source_id,
                target_id=target_id,
                relation_type=relation_type,
                confidence=confidence,
                created_at=created_at,
            )
        )

    # ---------- 查询 ----------

    def search(self, query: str, limit: int = 20) -> list[Knowledge]:
        """FTS5 全文搜索，失败时回退 LIKE（第 31 节）。"""
        q = query.strip()
        if not q:
            return []
        if self._fts_available:
            match_expr = _fts_match_query(q)
            if match_expr:
                try:
                    with self.engine.connect() as conn:
                        rows = conn.execute(
                            text(
                                f"SELECT k.id FROM {_FTS_TABLE} f "
                                "JOIN knowledge k ON k.id = f.rowid "
                                "WHERE knowledge_fts MATCH :q "
                                "ORDER BY bm25(knowledge_fts) LIMIT :limit"
                            ),
                            {"q": match_expr, "limit": limit},
                        ).fetchall()
                    if rows:
                        with Session(self.engine) as session:
                            ids = [r[0] for r in rows]
                            orms = (
                                session.query(KnowledgeORM)
                                .filter(KnowledgeORM.id.in_(ids))
                                .all()
                            )
                            order = {oid: i for i, oid in enumerate(ids)}
                            return [self._orm_to_model(o) for o in sorted(orms, key=lambda o: order[o.id])]
                except OperationalError:  # pragma: no cover
                    logger.warning("FTS 查询失败，回退 LIKE: %s", q)

        like = f"%{q}%"
        with Session(self.engine) as session:
            orms = (
                session.query(KnowledgeORM)
                .filter(or_(KnowledgeORM.title.like(like), KnowledgeORM.summary.like(like), KnowledgeORM.source.like(like)))
                .order_by(KnowledgeORM.title.like(like).desc(), KnowledgeORM.id)
                .limit(limit)
                .all()
            )
            return [self._orm_to_model(o) for o in orms]

    def get_knowledge(self, slug: str) -> Knowledge | None:
        with Session(self.engine) as session:
            orm = session.query(KnowledgeORM).filter_by(slug=slug).first()
            return self._orm_to_model(orm) if orm else None

    def list_knowledge(self, status: str | None = None) -> list[Knowledge]:
        """返回全部（或按状态过滤的）索引知识。"""
        with Session(self.engine) as session:
            query = session.query(KnowledgeORM).order_by(KnowledgeORM.id)
            if status:
                query = query.filter(KnowledgeORM.status == status)
            return [self._orm_to_model(o) for o in query.all()]

    def list_relations(self) -> list[KnowledgeRelation]:
        with Session(self.engine) as session:
            rows = (
                session.query(KnowledgeRelationORM)
                .join(KnowledgeORM, KnowledgeORM.id == KnowledgeRelationORM.source_id, isouter=True)
                .all()
            )
            result: list[KnowledgeRelation] = []
            for rel in rows:
                src = rel.source
                tgt = rel.target
                if src is None or tgt is None:
                    continue
                result.append(
                    KnowledgeRelation(
                        id=rel.id,
                        source_id=src.slug,
                        target_id=tgt.slug,
                        relation_type=rel.relation_type,
                        confidence=rel.confidence,
                        created_at=rel.created_at,
                    )
                )
            return result

    def relation_triples(self) -> list[tuple[str, str, str]]:
        """返回 (source_slug, target_slug, relation_type) 列表，供图谱构建。"""
        return [(r.source_id, r.target_id, r.relation_type.value) for r in self.list_relations()]

    def _orm_to_model(self, orm: KnowledgeORM) -> Knowledge:
        category_path = orm.category.path.split("/") if orm.category else []
        return Knowledge(
            id=orm.slug,
            title=orm.title,
            category=category_path,
            type=orm.type,
            summary=orm.summary,
            difficulty=orm.difficulty,
            importance=orm.importance,
            status=orm.status,
            verified=orm.verified,
            confidence=orm.confidence,
            file_path=orm.file_path,
            source=orm.source,
            created_at=orm.created_at,
            updated_at=orm.updated_at,
            tags=[t.name for t in orm.tags],
        )

    # ---------- 事件（第 25 节） ----------

    def upsert_event(self, event: KnowledgeEvent) -> None:
        with Session(self.engine) as session, session.begin():
            orm = session.query(EventORM).filter_by(event_id=event.event_id).first()
            if orm is None:
                session.add(
                    EventORM(
                        event_id=event.event_id,
                        source=event.source.value,
                        event_type=event.event_type.value,
                        session_id=event.session_id,
                        content=event.content,
                        status=event.status.value,
                        created_at=event.timestamp,
                    )
                )
            else:
                orm.source = event.source.value
                orm.event_type = event.event_type.value
                orm.session_id = event.session_id
                orm.content = event.content
                orm.status = event.status.value

    def update_event_status(
        self, event_id: str, status: EventStatus, processed_at: str | None = None
    ) -> None:
        with Session(self.engine) as session, session.begin():
            orm = session.query(EventORM).filter_by(event_id=event_id).first()
            if orm is None:
                return
            orm.status = status.value
            orm.processed_at = processed_at or datetime.now().isoformat(timespec="seconds")

    def list_events(self, status: EventStatus | None = None, limit: int = 100) -> list[KnowledgeEvent]:
        with Session(self.engine) as session:
            query = session.query(EventORM).order_by(EventORM.id.desc()).limit(limit)
            if status is not None:
                query = query.filter(EventORM.status == status.value)
            return [
                KnowledgeEvent(
                    event_id=e.event_id,
                    source=e.source,
                    event_type=e.event_type,
                    session_id=e.session_id,
                    content=e.content,
                    status=e.status,
                    timestamp=e.created_at,
                )
                for e in query.all()
            ]

    # ---------- 题目 / 错题查询 ----------

    def list_questions(self, subject: str | None = None, year: int | None = None) -> list[Question]:
        import json as _json

        with Session(self.engine) as session:
            query = session.query(QuestionORM).order_by(QuestionORM.qid)
            if subject:
                query = query.filter(QuestionORM.subject == subject)
            if year:
                query = query.filter(QuestionORM.year == year)
            result: list[Question] = []
            for q in query.all():
                try:
                    knowledge = _json.loads(q.knowledge or "[]")
                except ValueError:  # pragma: no cover
                    knowledge = []
                result.append(
                    Question(
                        id=q.qid,
                        year=q.year,
                        province=q.province,
                        subject=q.subject,
                        module=q.module,
                        category=q.category.path.split("/") if q.category else [],
                        question_type=q.question_type,
                        difficulty=q.difficulty,
                        content=q.content,
                        answer=q.answer,
                        analysis=q.analysis,
                        source=q.source,
                        knowledge=knowledge,
                        created_at=q.created_at,
                        updated_at=q.updated_at,
                        file_path=q.file_path,
                    )
                )
            return result

    def list_mistakes(self, resolved: bool | None = None) -> list[Mistake]:
        with Session(self.engine) as session:
            query = session.query(MistakeORM).order_by(MistakeORM.id.desc())
            if resolved is not None:
                query = query.filter(MistakeORM.resolved == resolved)
            return [
                Mistake(
                    id=m.mid,
                    question_id=m.question_id,
                    knowledge_id=m.knowledge_id,
                    mistake_type=m.mistake_type,
                    reason=m.reason,
                    correction=m.correction,
                    review_count=m.review_count,
                    resolved=m.resolved,
                    subject=m.subject,
                    created_at=m.created_at,
                    updated_at=m.updated_at,
                    file_path=m.file_path,
                )
                for m in query.all()
            ]

    # ---------- 复习记录（第 54 节，历史统计） ----------

    def insert_review_record(self, record: ReviewRecord) -> None:
        with Session(self.engine) as session, session.begin():
            session.add(
                ReviewRecordORM(
                    knowledge_id=record.knowledge_id,
                    review_date=record.review_date,
                    result=record.result.value,
                    confidence=record.confidence,
                    duration=record.duration,
                    created_at=record.created_at,
                )
            )

    def list_review_records(
        self, knowledge_id: str | None = None, limit: int = 200
    ) -> list[ReviewRecord]:
        with Session(self.engine) as session:
            query = session.query(ReviewRecordORM).order_by(ReviewRecordORM.id.desc())
            if knowledge_id:
                query = query.filter(ReviewRecordORM.knowledge_id == knowledge_id)
            query = query.limit(limit)
            return [
                ReviewRecord(
                    id=r.id,
                    knowledge_id=r.knowledge_id,
                    review_date=r.review_date,
                    result=r.result,
                    confidence=r.confidence,
                    duration=r.duration,
                    created_at=r.created_at,
                )
                for r in query.all()
            ]

    # ---------- 统计 ----------

    def stats(self) -> dict:
        with Session(self.engine) as session:
            total = session.query(KnowledgeORM).count()
            relations = session.query(KnowledgeRelationORM).count()
            categories = session.query(CategoryORM).count()
            tags = session.query(TagORM).count()
            pending = session.query(EventORM).filter_by(status="pending").count()
            questions = session.query(QuestionORM).count()
            mistakes = session.query(MistakeORM).count()
            unresolved_mistakes = session.query(MistakeORM).filter_by(resolved=False).count()
            review_records = session.query(ReviewRecordORM).count()
            by_status: dict[str, int] = {}
            for (status,) in session.query(KnowledgeORM.status).distinct().all():
                by_status[status] = session.query(KnowledgeORM).filter_by(status=status).count()
            by_subject: dict[str, int] = {}
            for orm in session.query(KnowledgeORM).all():
                subject = orm.category.subject if orm.category else "未分类"
                by_subject[subject] = by_subject.get(subject, 0) + 1
        return {
            "knowledge_total": total,
            "knowledge_by_status": by_status,
            "knowledge_by_subject": by_subject,
            "relations": relations,
            "categories": categories,
            "tags": tags,
            "questions": questions,
            "mistakes": mistakes,
            "unresolved_mistakes": unresolved_mistakes,
            "review_records": review_records,
            "events_pending": pending,
            "fts_available": self._fts_available,
        }


def _fts_match_query(query: str) -> str:
    """把用户查询转成 FTS5 前缀匹配表达式（适配中文分词）。

    中文被 unicode61 当作单 token，因此按词做前缀匹配：
    "增长率" -> '"增长率"*'；"增长 比重" -> '"增长"* OR "比重"*'
    """
    terms = [t.strip() for t in query.split() if t.strip()]
    if not terms:
        return ""
    parts = []
    for term in terms:
        escaped = term.replace('"', '""')
        parts.append(f'"{escaped}"*')
    return " OR ".join(parts)
