import uuid

from app.models import Document, ExtractedInvoice
from app.services.duplicate_service import (
    calculate_bytes_hash,
    check_duplicate,
    normalize_text,
    normalize_invoice_number,
)


def create_document(
    db,
    organization_id,
    file_hash,
    supplier=None,
    invoice_number=None,
):
    document = Document(
        id=str(uuid.uuid4()),
        organization_id=organization_id,
        uploaded_by=str(uuid.uuid4()),
        filename="facture.pdf",
        storage_path="storage/facture.pdf",
        mime_type="application/pdf",
        file_size=100,
        file_hash=file_hash,
        status="processed",
    )

    db.add(document)
    db.flush()

    if supplier is not None or invoice_number is not None:
        invoice = ExtractedInvoice(
            id=str(uuid.uuid4()),
            document_id=document.id,
            supplier_name=supplier,
            invoice_number=invoice_number,
        )
        db.add(invoice)

    db.commit()
    return document


def test_calculate_bytes_hash():
    result = calculate_bytes_hash(b"facture test")

    assert len(result) == 64
    assert result == calculate_bytes_hash(b"facture test")


def test_normalize_invoice_number():
    assert normalize_invoice_number("FAC-2026/001") == "fac2026001"


def test_normalize_french_supplier():
    assert normalize_text("Société Électricité") == "societeelectricite"


def test_normalize_arabic_supplier():
    normalized = normalize_text("شركة المحاسبة")

    assert normalized
    assert any("\u0600" <= char <= "\u06ff" for char in normalized)


def test_same_file_is_duplicate(db, organization_id):
    file_hash = calculate_bytes_hash(b"document identique")

    existing = create_document(
        db,
        organization_id,
        file_hash,
    )

    result = check_duplicate(
        db,
        organization_id,
        file_hash,
    )

    assert result["is_duplicate"] is True
    assert result["reason"] == "identical_file"
    assert result["existing_document"].id == existing.id


def test_same_invoice_is_duplicate(db, organization_id):
    create_document(
        db,
        organization_id,
        calculate_bytes_hash(b"premier fichier"),
        supplier="Société Électricité",
        invoice_number="FAC-2026/001",
    )

    result = check_duplicate(
        db,
        organization_id,
        calculate_bytes_hash(b"deuxieme fichier"),
        supplier_name="Societe Electricite",
        invoice_number="FAC2026001",
    )

    assert result["is_duplicate"] is True
    assert result["reason"] == "same_invoice"


def test_other_organization_is_not_duplicate(
    db,
    organization_id,
    other_organization_id,
):
    create_document(
        db,
        organization_id,
        calculate_bytes_hash(b"facture organisation A"),
        supplier="Fournisseur A",
        invoice_number="F001",
    )

    result = check_duplicate(
        db,
        other_organization_id,
        calculate_bytes_hash(b"autre fichier"),
        supplier_name="Fournisseur A",
        invoice_number="F001",
    )

    assert result["is_duplicate"] is False


def test_incomplete_invoice_fields_do_not_create_false_duplicate(
    db,
    organization_id,
):
    create_document(
        db,
        organization_id,
        calculate_bytes_hash(b"facture originale"),
        supplier="Fournisseur A",
        invoice_number="F001",
    )

    result = check_duplicate(
        db,
        organization_id,
        calculate_bytes_hash(b"nouveau fichier"),
        supplier_name=None,
        invoice_number=None,
    )

    assert result["is_duplicate"] is False


def test_invalid_hash_is_rejected(db, organization_id):
    try:
        check_duplicate(db, organization_id, "invalid")
        assert False, "Une erreur était attendue."
    except ValueError:
        assert True