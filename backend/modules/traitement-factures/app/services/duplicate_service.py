import hashlib
import unicodedata
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document, ExtractedInvoice


def calculate_file_hash(file_path: str) -> str:
    digest = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def calculate_bytes_hash(file_content: bytes) -> str:
    return hashlib.sha256(file_content).hexdigest()


def normalize_text(value: str | None) -> str:
    if value is None:
        return ""

    value = unicodedata.normalize("NFKD", str(value).strip().casefold())

    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )

    # isalnum() conserve les lettres arabes et les caractères Unicode.
    return "".join(char for char in value if char.isalnum())


def normalize_invoice_number(value: str | None) -> str:
    return normalize_text(value)


def normalize_amount(value) -> Decimal | None:
    if value is None:
        return None

    try:
        return Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError, TypeError):
        return None


def find_duplicate_by_hash(
    db: Session,
    organization_id: str,
    file_hash: str,
) -> Document | None:
    statement = (
        select(Document)
        .where(
            Document.organization_id == str(organization_id),
            Document.file_hash == file_hash,
        )
        .limit(1)
    )
    return db.scalars(statement).first()


def find_duplicate_invoice(
    db: Session,
    organization_id: str,
    supplier_name: str | None,
    invoice_number: str | None,
) -> Document | None:
    supplier = normalize_text(supplier_name)
    number = normalize_invoice_number(invoice_number)

    if not supplier or not number:
        return None

    statement = (
        select(Document, ExtractedInvoice)
        .join(
            ExtractedInvoice,
            ExtractedInvoice.document_id == Document.id,
        )
        .where(Document.organization_id == str(organization_id))
    )

    for document, invoice in db.execute(statement):
        if (
            normalize_text(invoice.supplier_name) == supplier
            and normalize_invoice_number(invoice.invoice_number) == number
        ):
            return document

    return None


def check_duplicate(
    db: Session,
    organization_id: str,
    file_hash: str,
    supplier_name: str | None = None,
    invoice_number: str | None = None,
) -> dict:
    if not organization_id:
        raise ValueError("organization_id est obligatoire.")

    if not file_hash or len(file_hash) != 64:
        raise ValueError("Le hash SHA-256 est invalide.")

    existing = find_duplicate_by_hash(
        db, str(organization_id), file_hash
    )

    if existing:
        return {
            "is_duplicate": True,
            "reason": "identical_file",
            "existing_document": existing,
        }

    if supplier_name and invoice_number:
        existing = find_duplicate_invoice(
            db,
            str(organization_id),
            supplier_name,
            invoice_number,
        )

        if existing:
            return {
                "is_duplicate": True,
                "reason": "same_invoice",
                "existing_document": existing,
            }

    return {
        "is_duplicate": False,
        "reason": None,
        "existing_document": None,
    }