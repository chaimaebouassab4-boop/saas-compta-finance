"""Create invoice review, event, and payment tables."""
from alembic import op
import sqlalchemy as sa


revision = "0001_module3"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "m3_invoices",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("invoice_number", sa.Text(), nullable=False),
        sa.Column("invoice_date", sa.Date(), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("counterparty_name", sa.Text(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("subtotal", sa.Numeric(14, 2), nullable=False),
        sa.Column("tax_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("total", sa.Numeric(14, 2), nullable=False),
        sa.Column("paid_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("document_path", sa.String(500), nullable=True),
        sa.Column("document_name", sa.String(255), nullable=True),
        sa.Column("extraction_mode", sa.String(30), nullable=False),
        sa.Column("extracted_fields", sa.JSON(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("validated_by", sa.String(36), nullable=True),
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_m3_invoices_organization_id", "m3_invoices", ["organization_id"])
    op.create_index("ix_m3_invoices_org_status", "m3_invoices", ["organization_id", "status"])
    op.create_table(
        "m3_invoice_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("invoice_id", sa.String(36), sa.ForeignKey("m3_invoices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_m3_invoice_events_invoice_id", "m3_invoice_events", ["invoice_id"])
    op.create_table(
        "m3_invoice_payments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("invoice_id", sa.String(36), sa.ForeignKey("m3_invoices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("paid_at", sa.Date(), nullable=False),
        sa.Column("method", sa.String(100), nullable=False),
        sa.Column("reference", sa.Text(), nullable=False),
        sa.Column("created_by", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_m3_payment_positive"),
    )
    op.create_index("ix_m3_invoice_payments_invoice_id", "m3_invoice_payments", ["invoice_id"])


def downgrade():
    op.drop_table("m3_invoice_payments")
    op.drop_table("m3_invoice_events")
    op.drop_index("ix_m3_invoices_org_status", table_name="m3_invoices")
    op.drop_index("ix_m3_invoices_organization_id", table_name="m3_invoices")
    op.drop_table("m3_invoices")
