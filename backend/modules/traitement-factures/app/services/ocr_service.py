import csv
import os
import xml.etree.ElementTree as ET

from io import BytesIO
from pathlib import Path

import pytesseract
from PIL import Image, ImageSequence
from pypdf import PdfReader


TESSERACT_CMD = os.getenv("TESSERACT_CMD")

if TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

OCR_LANGUAGES = os.getenv("OCR_LANGUAGES", "fra+eng+ara")

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp",
    ".xlsx", ".xls", ".xlsm", ".xlsb", ".ods",
    ".csv", ".txt", ".docx", ".odt", ".xml",
}


def _read_image_ocr(image: Image.Image) -> str:
    try:
        return pytesseract.image_to_string(
            image,
            lang=OCR_LANGUAGES,
            config="--oem 3 --psm 3",
        )
    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract est introuvable. Vérifie TESSERACT_CMD."
        ) from exc
    except pytesseract.TesseractError as exc:
        raise RuntimeError(
            "Erreur OCR. Vérifie que les langues configurées sont installées."
        ) from exc


def _extract_image(data: bytes) -> dict:
    pages = []
    texts = []

    try:
        with Image.open(BytesIO(data)) as image:
            for index, frame in enumerate(ImageSequence.Iterator(image), 1):
                frame_copy = frame.convert("RGB")
                try:
                    text = _read_image_ocr(frame_copy)
                finally:
                    frame_copy.close()

                pages.append({
                    "page": index,
                    "text": text,
                    "method": "ocr",
                })
                texts.append(text)

    except Exception as exc:
        if isinstance(exc, RuntimeError):
            raise
        raise ValueError("Image illisible ou format non reconnu.") from exc

    return {
        "text": "\n\n".join(texts),
        "pages": pages,
        "method": "ocr",
    }


def _extract_pdf(data: bytes) -> dict:
    try:
        reader = PdfReader(BytesIO(data), strict=False)

        if reader.is_encrypted:
            raise ValueError("Le PDF est protégé par mot de passe.")

        page_count = len(reader.pages)

        if page_count == 0:
            raise ValueError("Le PDF ne contient aucune page.")

        pages = []
        full_text = []

        # PyMuPDF n'est ouvert qu'une seule fois si une page nécessite l'OCR.
        pdf_document = None

        try:
            for index, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                method = "text"

                if len(text.strip()) < 30:
                    if pdf_document is None:
                        try:
                            import fitz
                            pdf_document = fitz.open(
                                stream=data,
                                filetype="pdf",
                            )
                        except ImportError as exc:
                            raise RuntimeError(
                                "Installe PyMuPDF : pip install pymupdf"
                            ) from exc

                    import fitz

                    pixmap = pdf_document[index].get_pixmap(
                        matrix=fitz.Matrix(2, 2),
                        alpha=False,
                    )

                    image = Image.frombytes(
                        "RGB",
                        (pixmap.width, pixmap.height),
                        pixmap.samples,
                    )

                    try:
                        text = _read_image_ocr(image)
                    finally:
                        image.close()

                    method = "ocr"

                pages.append({
                    "page": index + 1,
                    "text": text,
                    "method": method,
                })
                full_text.append(text)

        finally:
            if pdf_document is not None:
                pdf_document.close()

        methods = {page["method"] for page in pages}

        if methods == {"text"}:
            final_method = "pdf_text"
        elif methods == {"ocr"}:
            final_method = "pdf_ocr"
        else:
            final_method = "pdf_text_and_ocr"

        return {
            "text": "\n\n".join(full_text),
            "pages": pages,
            "method": final_method,
        }

    except (ValueError, RuntimeError):
        raise
    except Exception as exc:
        raise ValueError("PDF illisible ou endommagé.") from exc




def _extract_excel(data: bytes, extension: str) -> str:
    """
    Extraction des fichiers Excel en conservant :
    - les noms des feuilles ;
    - les coordonnées des cellules ;
    - les valeurs disponibles ;
    - les formules Excel ;
    - les lignes et colonnes, y compris les cellules vides.
    """

    result = []

    if extension == ".xlsb":
        from pyxlsb import open_workbook

        with open_workbook(BytesIO(data)) as workbook:
            for sheet_name in workbook.sheets:
                result.append(f"\n--- Feuille : {sheet_name} ---")

                with workbook.get_sheet(sheet_name) as sheet:
                    for row_index, row in enumerate(sheet.rows(), 1):
                        values = []

                        for col_index, cell in enumerate(row, 1):
                            if cell.v is not None:
                                values.append(
                                    f"COL{col_index}={cell.v}"
                                )

                        if values:
                            result.append(
                                f"LIGNE {row_index}: " + " | ".join(values)
                            )

        return "\n".join(result)

    if extension == ".xls":
        import xlrd

        workbook = xlrd.open_workbook(file_contents=data)

        for sheet in workbook.sheets():
            result.append(f"\n--- Feuille : {sheet.name} ---")

            for row_index in range(sheet.nrows):
                values = []

                for col_index in range(sheet.ncols):
                    value = sheet.cell_value(row_index, col_index)

                    if value not in ("", None):
                        values.append(
                            f"COL{col_index + 1}={value}"
                        )

                if values:
                    result.append(
                        f"LIGNE {row_index + 1}: " + " | ".join(values)
                    )

        return "\n".join(result)

    if extension == ".ods":
        import pandas as pd

        sheets = pd.read_excel(
            BytesIO(data),
            sheet_name=None,
            engine="odf",
            dtype=object,
        )

        for name, dataframe in sheets.items():
            result.append(f"\n--- Feuille : {name} ---")

            for row_index, row in enumerate(
                dataframe.itertuples(index=False, name=None), 1
            ):
                values = []

                for col_index, value in enumerate(row, 1):
                    if value is not None and str(value).strip():
                        values.append(f"COL{col_index}={value}")

                if values:
                    result.append(
                        f"LIGNE {row_index}: " + " | ".join(values)
                    )

        return "\n".join(result)

    from openpyxl import load_workbook

    # Lecture des valeurs calculées enregistrées dans le classeur.
    values_workbook = load_workbook(
        BytesIO(data),
        read_only=False,
        data_only=True,
    )

    # Lecture des formules originales.
    formulas_workbook = load_workbook(
        BytesIO(data),
        read_only=False,
        data_only=False,
    )

    try:
        for value_sheet, formula_sheet in zip(
            values_workbook.worksheets,
            formulas_workbook.worksheets,
        ):
            result.append(
                f"\n--- Feuille : {value_sheet.title} ---"
            )

            max_row = max(
                value_sheet.max_row,
                formula_sheet.max_row,
            )
            max_column = max(
                value_sheet.max_column,
                formula_sheet.max_column,
            )

            for row_index in range(1, max_row + 1):
                values = []

                for col_index in range(1, max_column + 1):
                    value_cell = value_sheet.cell(
                        row=row_index,
                        column=col_index,
                    )
                    formula_cell = formula_sheet.cell(
                        row=row_index,
                        column=col_index,
                    )

                    calculated_value = value_cell.value
                    formula_value = formula_cell.value
                    coordinate = value_cell.coordinate

                    if (
                        calculated_value is None
                        and formula_value is None
                    ):
                        continue

                    if (
                        isinstance(formula_value, str)
                        and formula_value.startswith("=")
                    ):
                        value_text = (
                            str(calculated_value)
                            if calculated_value is not None
                            else "VALEUR_CALCULEE_ABSENTE"
                        )

                        values.append(
                            f"{coordinate}={value_text} "
                            f"[FORMULE={formula_value}]"
                        )
                    else:
                        values.append(
                            f"{coordinate}={calculated_value}"
                        )

                if values:
                    result.append(
                        f"LIGNE {row_index}: " + " | ".join(values)
                    )

    finally:
        values_workbook.close()
        formulas_workbook.close()

    return "\n".join(result)




def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError("Encodage du fichier non reconnu.")


def _extract_csv(data: bytes) -> str:
    content = _decode_text(data)

    try:
        dialect = csv.Sniffer().sniff(content[:4096])
    except csv.Error:
        dialect = csv.excel

    reader = csv.reader(content.splitlines(), dialect)

    return "\n".join(
        " | ".join(row)
        for row in reader
    )


def _extract_docx(data: bytes) -> str:
    from docx import Document as WordDocument

    document = WordDocument(BytesIO(data))
    result = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            result.append(paragraph.text)

    for table in document.tables:
        for row in table.rows:
            result.append(" | ".join(cell.text for cell in row.cells))

    return "\n".join(result)


def _extract_odt(data: bytes) -> str:
    from odf.opendocument import load
    from odf import text as odf_text
    from odf.teletype import extractText

    document = load(BytesIO(data))
    paragraphs = document.getElementsByType(odf_text.P)

    return "\n".join(
        extractText(paragraph)
        for paragraph in paragraphs
    )


def _extract_xml(data: bytes) -> str:
    # Pour les fichiers XML provenant d'utilisateurs non fiables,
    # utiliser de préférence defusedxml et limiter la taille des fichiers.
    root = ET.fromstring(data)

    return "\n".join(
        value.strip()
        for value in root.itertext()
        if value.strip()
    )


def extract_document_content(
    file_path,
    filename: str | None = None,
    mime_type: str | None = None,
) -> dict:
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"Fichier introuvable : {file_path}")

    original_name = filename or path.name
    extension = Path(original_name).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Format non supporté : {extension}")

    data = path.read_bytes()

    if not data:
        raise ValueError("Le document est vide.")

    if extension == ".pdf":
        extracted = _extract_pdf(data)

    elif extension in {
        ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp"
    }:
        extracted = _extract_image(data)

    elif extension in {".xlsx", ".xls", ".xlsm", ".xlsb", ".ods"}:
        extracted = {
            "text": _extract_excel(data, extension),
            "pages": [],
            "method": "spreadsheet",
        }

    elif extension == ".csv":
        extracted = {
            "text": _extract_csv(data),
            "pages": [],
            "method": "csv",
        }

    elif extension == ".txt":
        extracted = {
            "text": _decode_text(data),
            "pages": [],
            "method": "text",
        }

    elif extension == ".docx":
        extracted = {
            "text": _extract_docx(data),
            "pages": [],
            "method": "word",
        }

    elif extension == ".odt":
        extracted = {
            "text": _extract_odt(data),
            "pages": [],
            "method": "odt",
        }

    elif extension == ".xml":
        extracted = {
            "text": _extract_xml(data),
            "pages": [],
            "method": "xml",
        }

    else:
        raise ValueError("Format non pris en charge.")

    return {
        "filename": original_name,
        "extension": extension,
        "mime_type": mime_type,
        "text": extracted["text"],
        "pages": extracted["pages"],
        "method": extracted["method"],
        "success": True,
    }


def extract_text_from_document(file_path, filename=None):
    return extract_document_content(
        file_path=file_path,
        filename=filename,
    )