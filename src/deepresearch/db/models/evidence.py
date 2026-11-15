from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Column,
    Float,
    ForeignKeyConstraint,
    Index,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    and_,
)
from sqlalchemy.orm import Mapped, foreign, mapped_column, relationship

from deepresearch.db.base import Base
from deepresearch.db.models.research_plan import ResearchSubQuestionORM

evidence_sub_questions = Table(
    "evidence_sub_questions",
    Base.metadata,
    Column("evidence_id", Uuid(as_uuid=True), primary_key=True, nullable=False),
    Column("sub_question_id", Uuid(as_uuid=True), primary_key=True, nullable=False),
    Column("job_id", Uuid(as_uuid=True), primary_key=True, nullable=False),
    ForeignKeyConstraint(
        ["evidence_id", "job_id"],
        ["evidence.evidence_id", "evidence.job_id"],
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["sub_question_id", "job_id"],
        ["research_sub_questions.sub_question_id", "research_sub_questions.job_id"],
        ondelete="CASCADE",
    ),
    Index("ix_evidence_sub_questions_job_id", "job_id"),
)


class EvidenceORM(Base):
    """Evidence extracted from a source during one execution attempt."""

    __tablename__ = "evidence"

    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(content)) BETWEEN 1 AND 10000",
            name="content_length",
        ),
        CheckConstraint(
            "relevance_score >= 0 AND relevance_score <= 1",
            name="valid_relevance_score",
        ),
        CheckConstraint(
            "credibility_score >= 0 AND credibility_score <= 1",
            name="valid_credibility_score",
        ),
        UniqueConstraint("evidence_id", "job_id", name="uq_evidence_id_job_id"),
        ForeignKeyConstraint(
            ["source_id", "execution_id", "job_id"],
            ["sources.source_id", "sources.execution_id", "sources.job_id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["execution_id", "job_id"],
            ["research_executions.execution_id", "research_executions.job_id"],
            ondelete="CASCADE",
        ),
        Index("ix_evidence_job_execution", "job_id", "execution_id"),
        Index("ix_evidence_source_id", "source_id"),
    )

    evidence_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    source_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    execution_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    job_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    relevance_score: Mapped[float] = mapped_column(Float, nullable=False)
    credibility_score: Mapped[float] = mapped_column(Float, nullable=False)

    sub_questions: Mapped[list[ResearchSubQuestionORM]] = relationship(
        secondary=evidence_sub_questions,
        primaryjoin=lambda: and_(
            EvidenceORM.evidence_id == foreign(evidence_sub_questions.c.evidence_id),
            EvidenceORM.job_id == foreign(evidence_sub_questions.c.job_id),
        ),
        secondaryjoin=lambda: and_(
            ResearchSubQuestionORM.sub_question_id
            == foreign(evidence_sub_questions.c.sub_question_id),
            ResearchSubQuestionORM.job_id == foreign(evidence_sub_questions.c.job_id),
        ),
        viewonly=True,
        lazy="selectin",
    )
