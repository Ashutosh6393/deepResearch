from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Column,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    and_,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, foreign, mapped_column, relationship

from deepresearch.db.base import Base
from deepresearch.db.models.evidence import EvidenceORM

report_evidence = Table(
    "report_evidence",
    Base.metadata,
    Column("report_id", Uuid(as_uuid=True), primary_key=True, nullable=False),
    Column("evidence_id", Uuid(as_uuid=True), primary_key=True, nullable=False),
    Column("job_id", Uuid(as_uuid=True), nullable=False),
    ForeignKeyConstraint(
        ["report_id", "job_id"],
        ["research_reports.report_id", "research_reports.job_id"],
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["evidence_id", "job_id"],
        ["evidence.evidence_id", "evidence.job_id"],
        ondelete="CASCADE",
    ),
    UniqueConstraint(
        "report_id",
        "evidence_id",
        "job_id",
        name="uq_report_evidence_report_evidence_job",
    ),
    Index("ix_report_evidence_job_id", "job_id"),
)

claim_evidence = Table(
    "claim_evidence",
    Base.metadata,
    Column("claim_id", Uuid(as_uuid=True), primary_key=True, nullable=False),
    Column("evidence_id", Uuid(as_uuid=True), primary_key=True, nullable=False),
    Column("report_id", Uuid(as_uuid=True), nullable=False),
    Column("job_id", Uuid(as_uuid=True), nullable=False),
    ForeignKeyConstraint(
        ["claim_id", "report_id", "job_id"],
        [
            "research_claims.claim_id",
            "research_claims.report_id",
            "research_claims.job_id",
        ],
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["report_id", "evidence_id", "job_id"],
        [
            "report_evidence.report_id",
            "report_evidence.evidence_id",
            "report_evidence.job_id",
        ],
        ondelete="CASCADE",
    ),
    Index("ix_claim_evidence_report_evidence", "report_id", "evidence_id"),
)


class ResearchReportORM(Base):
    """Persisted final report for a research job."""

    __tablename__ = "research_reports"

    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(title)) BETWEEN 1 AND 500", name="title_length"
        ),
        CheckConstraint(
            "char_length(btrim(executive_summary)) > 0",
            name="summary_not_empty",
        ),
        CheckConstraint(
            "char_length(btrim(methodology)) > 0", name="methodology_not_empty"
        ),
        CheckConstraint(
            "char_length(btrim(conclusion)) > 0", name="conclusion_not_empty"
        ),
        UniqueConstraint("report_id", "job_id", name="uq_research_reports_id_job_id"),
    )

    report_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    job_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("research_jobs.job_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    methodology: Mapped[str] = mapped_column(Text, nullable=False)
    conclusion: Mapped[str] = mapped_column(Text, nullable=False)
    limitations: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )

    claims: Mapped[list["ResearchClaimORM"]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ResearchClaimORM.position",
    )
    comparison_tables: Mapped[list["ComparisonTableORM"]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ComparisonTableORM.position",
    )
    evidence: Mapped[list[EvidenceORM]] = relationship(
        secondary=report_evidence,
        primaryjoin=lambda: and_(
            ResearchReportORM.report_id == foreign(report_evidence.c.report_id),
            ResearchReportORM.job_id == foreign(report_evidence.c.job_id),
        ),
        secondaryjoin=lambda: and_(
            EvidenceORM.evidence_id == foreign(report_evidence.c.evidence_id),
            EvidenceORM.job_id == foreign(report_evidence.c.job_id),
        ),
        viewonly=True,
        lazy="selectin",
    )


class ResearchClaimORM(Base):
    """A report claim and its confidence estimate."""

    __tablename__ = "research_claims"

    claim_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    report_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    job_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    limitations: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(statement)) BETWEEN 1 AND 5000",
            name="statement_length",
        ),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="valid_confidence"),
        CheckConstraint("position >= 0", name="valid_position"),
        ForeignKeyConstraint(
            ["report_id", "job_id"],
            ["research_reports.report_id", "research_reports.job_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "claim_id",
            "report_id",
            "job_id",
            name="uq_research_claims_id_report_job",
        ),
        UniqueConstraint(
            "report_id", "position", name="uq_research_claims_report_position"
        ),
    )

    report: Mapped[ResearchReportORM] = relationship(back_populates="claims")
    evidence: Mapped[list[EvidenceORM]] = relationship(
        secondary=claim_evidence,
        primaryjoin=lambda: and_(
            ResearchClaimORM.claim_id == foreign(claim_evidence.c.claim_id),
            ResearchClaimORM.report_id == foreign(claim_evidence.c.report_id),
            ResearchClaimORM.job_id == foreign(claim_evidence.c.job_id),
        ),
        secondaryjoin=lambda: and_(
            EvidenceORM.evidence_id == foreign(claim_evidence.c.evidence_id),
            EvidenceORM.job_id == foreign(claim_evidence.c.job_id),
        ),
        viewonly=True,
        lazy="selectin",
    )


class ComparisonTableORM(Base):
    """A comparison table included in a report."""

    __tablename__ = "research_comparison_tables"

    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(title)) BETWEEN 1 AND 500", name="title_length"
        ),
        CheckConstraint("position >= 0", name="valid_position"),
        CheckConstraint(
            """
            CASE
                WHEN jsonb_typeof(columns) = 'array'
                THEN jsonb_array_length(columns) > 0
                ELSE FALSE
            END
            """,
            name="columns_non_empty_array",
        ),
        CheckConstraint("jsonb_typeof(rows) = 'array'", name="valid_rows"),
        UniqueConstraint(
            "report_id",
            "position",
            name="uq_research_comparison_tables_report_position",
        ),
    )

    comparison_table_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    report_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("research_reports.report_id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    columns: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    rows: Mapped[list[list[str]]] = mapped_column(JSONB, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    report: Mapped[ResearchReportORM] = relationship(back_populates="comparison_tables")
