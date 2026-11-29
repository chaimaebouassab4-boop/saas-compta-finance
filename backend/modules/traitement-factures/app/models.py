
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    Numeric,
    Text
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def new_id():
    return str(uuid4())


def now():
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "m2_documents"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=new_id
    )

    organization_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        index=True
    )

    uploaded_by: Mapped[str] = mapped_column(
        String(36),
        nullable=False
    )

    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    storage_path: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    file_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="uploaded",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=now,
        nullable=False
    )

    extracted_invoice = relationship(
        "ExtractedInvoice",
        back_populates="document",
        uselist=False,
        cascade="all, delete-orphan"
    )


class ExtractedInvoice(Base):
    __tablename__ = "m2_extracted_invoices"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=new_id
    )

    document_id: Mapped[str] = mapped_column(
        ForeignKey("m2_documents.id"),
        unique=True,
        nullable=False
    )

    supplier_name: Mapped[str | None] = mapped_column(
        String(255)
    )

    invoice_number: Mapped[str | None] = mapped_column(
        String(100)
    )

    invoice_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    total_ht: Mapped[float | None] = mapped_column(
        Numeric(14, 2)
    )

    vat_amount: Mapped[float | None] = mapped_column(
        Numeric(14, 2)
    )

    total_ttc: Mapped[float | None] = mapped_column(
        Numeric(14, 2)
    )

    confidence_score: Mapped[float | None] = mapped_column(
        Numeric(5, 2)
    )

    document = relationship(
        "Document",
        back_populates="extracted_invoice"
    )
