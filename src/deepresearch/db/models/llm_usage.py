from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from deepresearch.db.base import Base


class LLMUsageORM(Base):
    """Token and cost usage for an LLM invocation."""

    __tablename__ = "llm_usage"

    __table_args__ = (
        CheckConstraint(
            "input_tokens >= 0 AND output_tokens >= 0",
            name="non_negative_token_counts",
        ),
        CheckConstraint(
            """
            estimated_cost_usd IS NULL
            OR (
                estimated_cost_usd >= 0
                AND estimated_cost_usd < 'Infinity'::numeric
            )
            """,
            name="non_negative_estimated_cost",
        ),
        CheckConstraint("char_length(btrim(provider)) > 0", name="provider_not_empty"),
        CheckConstraint("char_length(btrim(model)) > 0", name="model_not_empty"),
        Index("ix_llm_usage_execution_recorded_at", "execution_id", "recorded_at"),
        Index("ix_llm_usage_provider_model", "provider", "model"),
    )

    usage_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    execution_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("research_executions.execution_id", ondelete="CASCADE"),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(200), nullable=False)
    input_tokens: Mapped[int] = mapped_column(BigInteger, nullable=False)
    output_tokens: Mapped[int] = mapped_column(BigInteger, nullable=False)
    estimated_cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
