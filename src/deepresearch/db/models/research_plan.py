from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from deepresearch.db.base import Base


class ResearchPlanORM(Base):
    """One research plan per job."""

    __tablename__ = "research_plans"

    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(objective)) BETWEEN 10 AND 2000",
            name="objective_length",
        ),
        CheckConstraint(
            "priority IN ('low', 'medium', 'high')",
            name="valid_priority",
        ),

        CheckConstraint(
            """
            CASE
                WHEN jsonb_typeof(expected_source_types) = 'array'
                THEN jsonb_array_length(expected_source_types) > 0
                ELSE FALSE
            END
            """,
            name="expected_source_types_non_empty_array",
        ),
        UniqueConstraint("plan_id", "job_id", name="uq_research_plans_id_job_id"),
    )

    plan_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    job_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("research_jobs.job_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(
        String(20), nullable=False, default="medium", server_default="medium"
    )
    expected_source_types: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
    )
    sub_questions: Mapped[list["ResearchSubQuestionORM"]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ResearchSubQuestionORM.position",
    )
    search_queries: Mapped[list["ResearchSearchQueryORM"]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ResearchSearchQueryORM.position",
    )


class ResearchSubQuestionORM(Base):
    __tablename__ = "research_sub_questions"

    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(question)) BETWEEN 5 AND 1000",
            name="question_length",
        ),
        CheckConstraint("position >= 0", name="valid_position"),
        UniqueConstraint(
            "sub_question_id",
            "plan_id",
            "job_id",
            name="uq_research_sub_questions_id_plan_job",
        ),
        UniqueConstraint(
            "sub_question_id",
            "job_id",
            name="uq_research_sub_questions_id_job",
        ),
        UniqueConstraint(
            "plan_id",
            "position",
            name="uq_research_sub_questions_plan_position",
        ),
        ForeignKeyConstraint(
            ["plan_id", "job_id"],
            ["research_plans.plan_id", "research_plans.job_id"],
            ondelete="CASCADE",
        ),
    )

    sub_question_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    plan_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    job_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    plan: Mapped["ResearchPlanORM"] = relationship(back_populates="sub_questions")


class ResearchSearchQueryORM(Base):
    __tablename__ = "research_search_queries"

    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(query)) BETWEEN 3 AND 500",
            name="query_length",
        ),
        CheckConstraint("position >= 0", name="valid_position"),
        UniqueConstraint(
            "search_query_id",
            "plan_id",
            "job_id",
            name="uq_research_search_queries_id_plan_job",
        ),
        UniqueConstraint(
            "plan_id",
            "position",
            name="uq_research_search_queries_plan_position",
        ),
        ForeignKeyConstraint(
            ["plan_id", "job_id"],
            ["research_plans.plan_id", "research_plans.job_id"],
            ondelete="CASCADE",
        ),
    )

    search_query_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    plan_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    job_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    plan: Mapped["ResearchPlanORM"] = relationship(back_populates="search_queries")


class SearchQuerySubQuestionORM(Base):
    __tablename__ = "search_query_sub_questions"

    search_query_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    sub_question_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    plan_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    job_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)

    __table_args__ = (
        ForeignKeyConstraint(
            ["search_query_id", "plan_id", "job_id"],
            [
                "research_search_queries.search_query_id",
                "research_search_queries.plan_id",
                "research_search_queries.job_id",
            ],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["sub_question_id", "plan_id", "job_id"],
            [
                "research_sub_questions.sub_question_id",
                "research_sub_questions.plan_id",
                "research_sub_questions.job_id",
            ],
            ondelete="CASCADE",
        ),
        Index("ix_search_query_sub_questions_plan_id", "plan_id"),
    )
