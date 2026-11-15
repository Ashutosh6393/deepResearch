from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from deepresearch.db.base import Base


class ResearchExecutionORM(Base):
    """One execution attempt for a research job."""

    __tablename__ = "research_executions"

    __table_args__ = (
        CheckConstraint(
            "execution_status IN ('running', 'completed', 'failed', 'cancelled')",
            name="valid_execution_status",
        ),
        CheckConstraint(
            """
            (execution_status = 'running' AND completed_at IS NULL)
            OR
            (execution_status IN ('completed', 'failed', 'cancelled')
             AND completed_at IS NOT NULL)
            """,
            name="valid_execution_timestamps",
        ),
        CheckConstraint(
            "completed_at IS NULL OR completed_at >= started_at",
            name="valid_execution_time_range",
        ),
        CheckConstraint(
            """
            iteration_count >= 0 AND total_tokens >= 0 AND search_count >= 0
            AND extraction_count >= 0 AND retry_count >= 0 AND fallback_count >= 0
            """,
            name="non_negative_execution_counters",
        ),
        CheckConstraint(
            """
            estimated_cost_usd >= 0
            AND estimated_cost_usd < 'Infinity'::numeric
            """,
            name="non_negative_execution_cost",
        ),
        UniqueConstraint(
            "execution_id",
            "job_id",
            name="uq_research_executions_id_job_id",
        ),
        Index("ix_research_executions_job_started_at", "job_id", "started_at"),
    )

    execution_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    job_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("research_jobs.job_id", ondelete="CASCADE"),
        nullable=False,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    iteration_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    estimated_cost_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 6), nullable=False, default=Decimal(0), server_default="0"
    )
    search_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    extraction_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    retry_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    fallback_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    model_versions: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    execution_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="running", server_default="running"
    )
