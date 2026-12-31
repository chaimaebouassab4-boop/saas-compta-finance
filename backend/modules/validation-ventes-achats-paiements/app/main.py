from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .database import get_db
from .models import Invoice, InvoiceEvent, InvoicePayment, now
from .schemas import InvoiceCreate, InvoiceUpdate, PaymentCreate, ReasonBody
from .security import authenticated_user, organization_role


app = FastAPI(title="Mizane - validation, ventes, achats et paiements")


def line_data(line: dict):
    return {
        "description": line["description"],
        "quantity": float(line["quantity"]),
        "unit_price": float(line["unit_price"]),
        "tax_rate": float(line["tax_rate"]),
    }


def serialize(invoice: Invoice):
    return {
        "id": invoice.id,
        "organization_id": invoice.organization_id,
        "kind": invoice.kind,
        "status": invoice.status,
        "invoice_number": invoice.invoice_number,
        "invoice_date": invoice.invoice_date,
        "due_date": invoice.due_date,
        "counterparty_name": invoice.counterparty_name,
        "currency": invoice.currency,
        "subtotal": float(invoice.subtotal),
        "tax_amount": float(invoice.tax_amount),
        "total": float(invoice.total),
        "paid_amount": float(invoice.paid_amount),
        "document_path": invoice.document_path,
        "document_name": invoice.document_name,
        "extraction_mode": invoice.extraction_mode,
        "extracted_fields": [line_data(line) for line in invoice.extracted_fields]
        if isinstance(invoice.extracted_fields, list)
        else invoice.extracted_fields,
        "notes": invoice.notes,
        "rejection_reason": invoice.rejection_reason,
        "validated_by": invoice.validated_by,
        "validated_at": invoice.validated_at.isoformat() if invoice.validated_at else None,
        "created_by": invoice.created_by,
        "created_at": invoice.created_at.isoformat(),
        "updated_at": invoice.updated_at.isoformat(),
    }


def can_process(role: str) -> bool:
    return role in ("company_owner", "accountant", "firm_manager")

LOCKED_STATUSES = {"validated", "rejected", "partially_paid", "paid"}
TRANSITIONS = {
    "imported": {"needs_review", "needs_correction", "validated"},
    "needs_review": {"needs_correction", "validated"},
    "needs_correction": {"needs_review", "validated"},
    "draft": {"issued"},
    "issued": set(),
}


def check_transition(current: str, target: str):
    if target != current and target not in TRANSITIONS.get(current, set()):
        raise HTTPException(409, f"Transition interdite : {current} vers {target}")


def load_for_processing(db: Session, authorization: str | None, invoice_id: UUID):
    user_id = authenticated_user(db, authorization)
    invoice = db.get(Invoice, str(invoice_id), with_for_update=True)
    if not invoice:
        raise HTTPException(404, "Facture introuvable")
    role = organization_role(db, user_id, invoice.organization_id)
    if not can_process(role):
        raise HTTPException(403, "Action réservée au comptable ou au dirigeant")
    return user_id, invoice

def validate_issue(db: Session, values: dict, organization_id: str, kind: str, exclude_id: str | None = None):
    if (
        not values["invoice_number"]
        or not values["counterparty_name"]
        or not values["invoice_date"]
        or not values["due_date"]
        or values["due_date"] < values["invoice_date"]
        or values["total"] <= 0
        or abs(values["subtotal"] + values["tax_amount"] - values["total"]) > Decimal("0.011")
    ):
        raise HTTPException(422, "La facture est incomplète ou ses montants sont incohérents")
    duplicate_query = select(Invoice.id).where(
        Invoice.organization_id == organization_id,
        Invoice.kind == kind,
        Invoice.invoice_number == values["invoice_number"],
        Invoice.counterparty_name == values["counterparty_name"],
    )
    if exclude_id:
        duplicate_query = duplicate_query.where(Invoice.id != exclude_id)
    if db.scalar(duplicate_query):
        raise HTTPException(409, "Doublon possible : même numéro et même tiers")


@app.get("/invoices")
def list_invoices(
    organization_id: UUID = Query(...),
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user_id = authenticated_user(db, authorization)
    organization_role(db, user_id, str(organization_id))
    rows = db.scalars(
        select(Invoice)
        .where(Invoice.organization_id == str(organization_id))
        .order_by(Invoice.created_at.desc())
    ).all()
    return [serialize(invoice) for invoice in rows]


@app.post("/invoices", status_code=201)
def create_invoice(
    body: InvoiceCreate,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user_id = authenticated_user(db, authorization)
    organization_role(db, user_id, str(body.organization_id))
    if body.status == "validated":
        raise HTTPException(422, "Une facture doit être validée depuis le workflow de révision")
    if body.status == "issued":
        validate_issue(
            db,
            body.model_dump(),
            str(body.organization_id),
            body.kind,
        )
    if body.document_path and db.execute(
        text(
            "SELECT 1 FROM m2_documents "
            "WHERE id = :document_id AND organization_id = :organization_id"
        ),
        {"document_id": body.document_path, "organization_id": str(body.organization_id)},
    ).scalar_one_or_none() is None:
        raise HTTPException(422, "Le document n’appartient pas à cette organisation")
    invoice = Invoice(
        **body.model_dump(exclude={"organization_id", "extracted_fields"}),
        organization_id=str(body.organization_id),
        created_by=user_id,
        extracted_fields=[line_data(line.model_dump()) for line in body.extracted_fields],
    )
    db.add(invoice)
    db.flush()
    db.add(InvoiceEvent(invoice_id=invoice.id, user_id=user_id, action="invoice_created", details={}))
    db.commit()
    db.refresh(invoice)
    return serialize(invoice)


@app.patch("/invoices/{invoice_id}")
def update_invoice(
    invoice_id: UUID,
    body: InvoiceUpdate,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user_id = authenticated_user(db, authorization)
    invoice = db.get(Invoice, str(invoice_id))
    if not invoice:
        raise HTTPException(404, "Facture introuvable")
    role = organization_role(db, user_id, invoice.organization_id)
    if user_id != invoice.created_by and not can_process(role):
        raise HTTPException(403, "Modification interdite")

    if invoice.status in LOCKED_STATUSES:
        raise HTTPException(409, "Facture verrouillée : utilisez « rouvrir » pour la corriger")
    changes = body.model_dump(exclude_unset=True)
    next_status = changes.get("status", invoice.status)
    check_transition(invoice.status, next_status)
    if changes.get("status") in ("paid", "partially_paid"):
        raise HTTPException(422, "Le statut de paiement est géré par l’enregistrement des paiements")
    if next_status == "validated" and not can_process(role):
        raise HTTPException(403, "La validation est réservée au comptable")
    target = {key: changes.get(key, getattr(invoice, key)) for key in (
        "invoice_number", "invoice_date", "due_date", "counterparty_name",
        "subtotal", "tax_amount", "total",
    )}
    if next_status in ("validated", "issued"):
        validate_issue(
            db,
            target,
            invoice.organization_id,
            invoice.kind,
            invoice.id,
        )
    before = {
        "status": invoice.status,
        "number": invoice.invoice_number,
        "date": invoice.invoice_date.isoformat() if invoice.invoice_date else None,
        "counterparty": invoice.counterparty_name,
        "subtotal": float(invoice.subtotal),
        "tax": float(invoice.tax_amount),
        "total": float(invoice.total),
    }
    if "extracted_fields" in changes:
        changes["extracted_fields"] = [line_data(line) for line in changes["extracted_fields"]]
    for key, value in changes.items():
        setattr(invoice, key, value)
    invoice.updated_at = now()
    if next_status == "validated" and body.status == "validated":
        invoice.validated_by = user_id
        invoice.validated_at = invoice.updated_at
    if body.status is not None and body.status != before["status"]:
        action = {
            "validated": "invoice_validated",
            "needs_correction": "correction_requested",
        }.get(body.status, "status_changed")
    else:
        action = "invoice_edited"
    db.add(
        InvoiceEvent(
            invoice_id=invoice.id,
            user_id=user_id,
            action=action,
            details={"before": before, "after": {
                "status": invoice.status,
                "number": invoice.invoice_number,
                "date": invoice.invoice_date.isoformat() if invoice.invoice_date else None,
                "counterparty": invoice.counterparty_name,
                "subtotal": float(invoice.subtotal),
                "tax": float(invoice.tax_amount),
                "total": float(invoice.total),
            }},
        )
    )
    db.commit()
    db.refresh(invoice)
    return serialize(invoice)

@app.post("/invoices/{invoice_id}/reject")
def reject_invoice(
    invoice_id: UUID,
    body: ReasonBody,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user_id, invoice = load_for_processing(db, authorization, invoice_id)
    if invoice.status not in ("imported", "needs_review", "needs_correction"):
        raise HTTPException(409, "Seule une facture non validée peut être rejetée")
    before = invoice.status
    invoice.status = "rejected"
    invoice.rejection_reason = body.reason
    invoice.updated_at = now()
    db.add(InvoiceEvent(invoice_id=invoice.id, user_id=user_id, action="invoice_rejected",
                        details={"before": before, "reason": body.reason}))
    db.commit()
    db.refresh(invoice)
    return serialize(invoice)


@app.post("/invoices/{invoice_id}/reopen")
def reopen_invoice(
    invoice_id: UUID,
    body: ReasonBody,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user_id, invoice = load_for_processing(db, authorization, invoice_id)
    if invoice.status not in ("validated", "rejected"):
        raise HTTPException(409, "Seule une facture validée ou rejetée peut être rouverte")
    if Decimal(invoice.paid_amount) > 0:
        raise HTTPException(409, "Une facture avec paiement ne peut pas être rouverte")
    before = invoice.status
    invoice.status = "needs_review"
    invoice.validated_by = None
    invoice.validated_at = None
    invoice.rejection_reason = ""
    invoice.updated_at = now()
    db.add(InvoiceEvent(invoice_id=invoice.id, user_id=user_id, action="invoice_reopened",
                        details={"before": before, "reason": body.reason}))
    db.commit()
    db.refresh(invoice)
    return serialize(invoice)

@app.get("/invoices/{invoice_id}/events")
def invoice_events(
    invoice_id: UUID,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user_id = authenticated_user(db, authorization)
    invoice = db.get(Invoice, str(invoice_id))
    if not invoice:
        raise HTTPException(404, "Facture introuvable")
    role = organization_role(db, user_id, invoice.organization_id)
    if not can_process(role):
        raise HTTPException(403, "Enregistrement de paiement interdit")
    events = db.scalars(
        select(InvoiceEvent)
        .where(InvoiceEvent.invoice_id == invoice.id)
        .order_by(InvoiceEvent.created_at.desc())
    ).all()
    return [
        {
            "id": event.id,
            "invoice_id": event.invoice_id,
            "user_id": event.user_id,
            "action": event.action,
            "details": event.details,
            "created_at": event.created_at.isoformat(),
        }
        for event in events
    ]


@app.post("/invoices/{invoice_id}/payments", status_code=201)
def create_payment(
    invoice_id: UUID,
    body: PaymentCreate,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user_id = authenticated_user(db, authorization)
    invoice = db.get(Invoice, str(invoice_id), with_for_update=True)
    if not invoice:
        raise HTTPException(404, "Facture introuvable")
    if not can_process(organization_role(db, user_id, invoice.organization_id)):
        raise HTTPException(403, "Consultation de l'historique réservée au comptable ou au dirigeant")
    if invoice.kind != "sale" or invoice.status not in ("issued", "partially_paid", "paid"):
        raise HTTPException(409, "Le paiement nécessite une facture de vente émise")
    amount = Decimal(body.amount)
    if amount > Decimal(invoice.total) - Decimal(invoice.paid_amount):
        raise HTTPException(422, "Le paiement dépasse le solde restant")
    payment = InvoicePayment(
        invoice_id=invoice.id,
        amount=amount,
        paid_at=body.paid_at,
        method=body.method,
        reference=body.reference,
        created_by=user_id,
    )
    invoice.paid_amount = Decimal(invoice.paid_amount) + amount
    invoice.status = "paid" if invoice.paid_amount >= invoice.total else "partially_paid"
    invoice.updated_at = now()
    db.add(payment)
    db.flush()
    db.add(
        InvoiceEvent(
            invoice_id=invoice.id,
            user_id=user_id,
            action=f"Paiement : {amount:.2f} MAD",
            details={"payment_id": payment.id, "amount": str(amount), "method": body.method},
        )
    )
    db.commit()
    db.refresh(invoice)
    return serialize(invoice)


@app.get("/")
def home():
    return {"message": "API Validation, ventes, achats et paiements", "status": "running"}


@app.get("/health")
def health():
    return {"status": "ok"}
