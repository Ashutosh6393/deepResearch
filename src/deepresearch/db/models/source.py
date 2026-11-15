from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from deepresearch.db.base import Base


class SourceORM(Base):
    """A source retrieved during a specific execution attempt."""

    __tablename__ = "sources"

    __table_args__ = (
        CheckConstraint(
            "extraction_status IN ('pending', 'succeeded', 'failed', 'partial')",
            name="valid_extraction_status",
        ),
        CheckConstraint(
            """
            (
                extraction_status IN ('succeeded', 'partial')
                AND extracted_content IS NOT NULL
                AND char_length(btrim(extracted_content)) > 0
                AND content_hash IS NOT NULL
            )
            OR
            (
                extraction_status IN ('pending', 'failed')
                AND extracted_content IS NULL
                AND content_hash IS NULL
            )
            """,
            name="valid_extraction_state",
        ),
        CheckConstraint("char_length(btrim(canonical_url)) > 0", name="canonical_url_not_empty"),
        CheckConstraint("char_length(btrim(title)) > 0", name="title_not_empty"),
        CheckConstraint("char_length(btrim(domain)) BETWEEN 1 AND 255", name="valid_domain_length"),
        CheckConstraint(
            "content_hash IS NULL OR content_hash ~ '^[a-f0-9]{64}$'",
            name="valid_content_hash",
        ),
        CheckConstraint(
            "publication_date IS NULL OR publication_date <= retrieval_timestamp",
            name="valid_publication_date",
        ),
        UniqueConstraint(
            "source_id", "execution_id", "job_id",
            name="uq_sources_id_execution_job",
        ),
        ForeignKeyConstraint(
            ["execution_id", "job_id"],
            ["research_executions.execution_id", "research_executions.job_id"],
            ondelete="CASCADE",
        ),
        Index("ix_sources_job_domain", "job_id", "domain"),
        Index("ix_sources_content_hash", "content_hash"),
        Index("ix_sources_extraction_status", "extraction_status"),
    )

    source_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    execution_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    job_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    canonical_url: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False)
    extracted_content: Mapped[str | None] = mapped_column(Text)
    content_hash: Mapped[str | None] = mapped_column(String(64))
    publication_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retrieval_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    extraction_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending"
    )
