from io import BytesIO

from reportlab.pdfgen import canvas

from app.models import Document, ExtractedInvoice
from app.database import SessionLocal


def create_invoice_pdf():
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)

    pdf.drawString(50, 780, "Fournisseur : Societe Atlas")
    pdf.drawString(50, 750, "Numero facture : FAC-TEST-2026-001")
    pdf.drawString(50, 720, "Date facture : 01/11/2026")
    pdf.drawString(50, 690, "Total HT : 1000.00")
    pdf.drawString(50, 660, "Total TVA : 200.00")
    pdf.drawString(50, 630, "Total TTC : 1200.00")

    pdf.save()
    return buffer.getvalue()


def test_upload_valid_invoice(
    client,
    auth_headers,
    organization_id,
):
    pdf_content = create_invoice_pdf()

    response = client.post(
        "/invoices/upload",
        headers=auth_headers,
        data={"organization_id": organization_id},
        files={
            "file": (
                "facture-test-unique.pdf",
                pdf_content,
                "application/pdf",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["document"]["filename"] == "facture-test-unique.pdf"
    assert data["document"]["status"] == "processed"
    assert data["extraction"]["supplier_name"] == "Societe Atlas"
    assert data["extraction"]["invoice_number"] == "FAC-TEST-2026-001"
    assert data["extraction"]["total_ttc"] == "1200.00"


def test_same_file_is_rejected_as_duplicate(
    client,
    auth_headers,
    organization_id,
):
    pdf_content = create_invoice_pdf()

    first_response = client.post(
        "/invoices/upload",
        headers=auth_headers,
        data={"organization_id": organization_id},
        files={
            "file": (
                "premier-fichier.pdf",
                pdf_content,
                "application/pdf",
            )
        },
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/invoices/upload",
        headers=auth_headers,
        data={"organization_id": organization_id},
        files={
            "file": (
                "copie-fichier.pdf",
                pdf_content,
                "application/pdf",
            )
        },
    )

    assert second_response.status_code == 409
    assert second_response.json()["detail"]["reason"] == "identical_file"


def test_upload_without_token_is_rejected(
    client,
    organization_id,
):
    response = client.post(
        "/invoices/upload",
        data={"organization_id": organization_id},
        files={
            "file": (
                "facture.pdf",
                create_invoice_pdf(),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 401


def test_upload_to_another_organization_is_rejected(
    client,
    auth_headers,
    other_organization_id,
):
    response = client.post(
        "/invoices/upload",
        headers=auth_headers,
        data={"organization_id": other_organization_id},
        files={
            "file": (
                "facture.pdf",
                create_invoice_pdf(),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 403


def test_unsupported_file_is_rejected(
    client,
    auth_headers,
    organization_id,
):
    response = client.post(
        "/invoices/upload",
        headers=auth_headers,
        data={"organization_id": organization_id},
        files={
            "file": (
                "document.exe",
                b"contenu interdit",
                "application/octet-stream",
            )
        },
    )

    assert response.status_code == 415