from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, Index, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from deepresearch.db.base import Base


class ResearchJobORM(Base):
    """Persistence model for a research job."""

    __tablename__ = "research_jobs"

    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(query)) BETWEEN 1 AND 2000",
            name="query_length",
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed', 'cancelled')",
            name="valid_status",
        ),
        CheckConstraint(
            """
            (
                status = 'queued'
                AND started_at IS NULL
                AND completed_at IS NULL
                AND failure_reason IS NULL
            )
            OR (
                status = 'running'
                AND started_at IS NOT NULL
                AND completed_at IS NULL
                AND failure_reason IS NULL
            )
            OR (
                status = 'completed'
                AND started_at IS NOT NULL
                AND completed_at IS NOT NULL
                AND failure_reason IS NULL
            )
            OR (
                status = 'failed'
                AND completed_at IS NOT NULL
                AND failure_reason IS NOT NULL
                AND char_length(btrim(failure_reason)) > 0
            )
            OR (
                status = 'cancelled'
                AND completed_at IS NOT NULL
                AND failure_reason IS NULL
            )
            """,
            name="valid_status_timestamps",
        ),
        CheckConstraint(
            "completed_at IS NULL OR completed_at >= created_at",
            name="valid_completion_time",
        ),
        CheckConstraint(
            "started_at IS NULL OR started_at >= created_at",
            name="valid_start_time",
        ),
        CheckConstraint(
            "completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at",
            name="valid_job_time_range",
        ),
        Index("ix_research_jobs_status_created_at", "status", "created_at"),
    )

    job_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="queued", server_default="queued"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failure_reason: Mapped[str | None] = mapped_column(Text)
