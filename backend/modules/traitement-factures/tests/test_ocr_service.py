from pathlib import Path

import pytest

from PIL import Image, ImageDraw

from reportlab.pdfgen import canvas
from openpyxl import Workbook

from app.services.ocr_service import extract_document_content


def create_text_pdf(path: Path):
    pdf = canvas.Canvas(str(path))
    pdf.drawString(50, 780, "Facture fournisseur : Societe Atlas")
    pdf.drawString(50, 750, "Numero facture : FAC-2026-001")
    pdf.drawString(50, 720, "Total TTC : 1200.00")
    pdf.save()


def create_image(path: Path):
    image = Image.new("RGB", (1400, 500), "white")
    draw = ImageDraw.Draw(image)

    draw.text(
        (40, 50),
        "FACTURE - SOCIETE ATLAS - FAC-2026-001",
        fill="black",
    )
    draw.text(
        (40, 150),
        "TOTAL TTC : 1200.00",
        fill="black",
    )

    image.save(path)


def create_excel(path: Path):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Facture"

    sheet.append(["Fournisseur", "Numero", "Total TTC"])
    sheet.append(["Societe Atlas", "FAC-2026-001", 1200])

    workbook.save(path)


def test_pdf_text_extraction(tmp_path):
    path = tmp_path / "facture.pdf"
    create_text_pdf(path)

    result = extract_document_content(path)

    assert result["success"] is True
    assert "Societe Atlas" in result["text"]
    assert "FAC-2026-001" in result["text"]
    assert result["method"] == "pdf_text"


def test_image_ocr(tmp_path):
    try:
        import pytesseract

        pytesseract.get_tesseract_version()
    except Exception:
        pytest.skip("Tesseract n'est pas disponible sur cette machine.")

    path = tmp_path / "facture.png"
    create_image(path)

    result = extract_document_content(path)

    assert result["success"] is True
    assert result["method"] == "ocr"
    assert result["text"].strip()


def test_excel_extraction(tmp_path):
    path = tmp_path / "facture.xlsx"
    create_excel(path)

    result = extract_document_content(path)

    assert result["success"] is True
    assert "Societe Atlas" in result["text"]
    assert "FAC-2026-001" in result["text"]
    assert result["method"] == "spreadsheet"


def test_csv_extraction(tmp_path):
    path = tmp_path / "facture.csv"
    path.write_text(
        "Fournisseur;Numero;Total TTC\nSociete Atlas;FAC-001;1200",
        encoding="utf-8",
    )

    result = extract_document_content(path)

    assert "Societe Atlas" in result["text"]
    assert "FAC-001" in result["text"]


def test_txt_extraction(tmp_path):
    path = tmp_path / "facture.txt"
    path.write_text(
        "Facture Societe Atlas FAC-001",
        encoding="utf-8",
    )

    result = extract_document_content(path)

    assert "Societe Atlas" in result["text"]


def test_empty_file_is_rejected(tmp_path):
    path = tmp_path / "vide.txt"
    path.write_bytes(b"")

    with pytest.raises(ValueError):
        extract_document_content(path)


def test_unsupported_extension_is_rejected(tmp_path):
    path = tmp_path / "document.exe"
    path.write_bytes(b"contenu")

    with pytest.raises(ValueError):
        extract_document_content(path)


def test_missing_file_is_rejected(tmp_path):
    path = tmp_path / "absent.pdf"

    with pytest.raises(FileNotFoundError):
        extract_document_content(path)