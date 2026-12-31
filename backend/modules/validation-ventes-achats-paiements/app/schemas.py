from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Line(BaseModel):
    description: str
    quantity: Decimal = Field(gt=0)
    unit_price: Decimal = Field(ge=0)
    tax_rate: Decimal = Field(ge=0, le=100)


class InvoiceCreate(BaseModel):
    organization_id: UUID
    kind: Literal["purchase", "sale"]
    status: Literal["imported", "needs_review", "needs_correction", "draft", "issued"] = "imported"
    invoice_number: str = ""
    invoice_date: date | None = None
    due_date: date | None = None
    counterparty_name: str = ""
    currency: str = "MAD"
    subtotal: Decimal = Field(default=Decimal("0"), ge=0)
    tax_amount: Decimal = Field(default=Decimal("0"), ge=0)
    total: Decimal = Field(default=Decimal("0"), ge=0)
    document_path: str | None = None
    document_name: str | None = None
    extraction_mode: str = "manual"
    extracted_fields: list[Line] = Field(default_factory=list)
    notes: str = ""


class InvoiceUpdate(BaseModel):
    status: Literal["imported", "needs_review", "needs_correction", "validated", "draft", "issued"] | None = None
    invoice_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    counterparty_name: str | None = None
    subtotal: Decimal | None = Field(default=None, ge=0)
    tax_amount: Decimal | None = Field(default=None, ge=0)
    total: Decimal | None = Field(default=None, ge=0)
    extracted_fields: list[Line] | None = None
    notes: str | None = None


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    paid_at: date
    method: str = Field(min_length=1, max_length=100)
    reference: str = ""


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    kind: str
    status: str
    invoice_number: str
    invoice_date: date | None
    due_date: date | None
    counterparty_name: str
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    total: Decimal
    paid_amount: Decimal
    document_path: str | None
    document_name: str | None
    extraction_mode: str
    extracted_fields: list
    notes: str
    validated_by: str | None
    validated_at: str | None
    created_by: str
    created_at: str
    updated_at: str

class ReasonBody(BaseModel):
    reason: str = Field(min_length=3, max_length=500)
