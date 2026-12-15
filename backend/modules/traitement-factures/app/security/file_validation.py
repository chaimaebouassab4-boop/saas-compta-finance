from io import BytesIO
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET

from fastapi import HTTPException, UploadFile
from pypdf import PdfReader
from PIL import Image, UnidentifiedImageError


MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp",
    ".xlsx", ".xlsm", ".xls", ".xlsb", ".ods",
    ".csv", ".txt",
    ".docx", ".odt",
    ".xml",
}


def _validate_pdf(content: bytes) -> None:
    if not content.startswith(b"%PDF-"):
        raise HTTPException(415, "Le contenu n'est pas un PDF valide.")

    try:
        reader = PdfReader(BytesIO(content), strict=True)

        if reader.is_encrypted:
            raise HTTPException(
                400,
                "Les PDF protégés par mot de passe ne sont pas acceptés."
            )

        if len(reader.pages) == 0:
            raise HTTPException(400, "Le PDF ne contient aucune page.")

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400, "Le PDF est endommagé ou illisible.") from exc


def _validate_image(content: bytes) -> None:
    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(415, "Image invalide ou illisible.") from exc


def _validate_zip_document(content: bytes, extension: str) -> None:
    if not zipfile.is_zipfile(BytesIO(content)):
        raise HTTPException(415, "Le document bureautique est invalide.")

    try:
        with zipfile.ZipFile(BytesIO(content)) as archive:
            names = set(archive.namelist())

            if extension in {".xlsx", ".xlsm"}:
                valid = "[Content_Types].xml" in names and "xl/workbook.xml" in names
            elif extension == ".docx":
                valid = "[Content_Types].xml" in names and "word/document.xml" in names
            elif extension == ".ods":
                valid = "content.xml" in names
            else:
                valid = True

            if not valid:
                raise HTTPException(
                    415,
                    "Le contenu ne correspond pas à l'extension annoncée."
                )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400, "Archive bureautique illisible.") from exc


def _validate_xml(content: bytes) -> None:
    try:
        ET.fromstring(content)
    except ET.ParseError as exc:
        raise HTTPException(400, "Le fichier XML est invalide.") from exc


async def validate_file(file: UploadFile) -> bytes:
    if not file.filename:
        raise HTTPException(400, "Nom de fichier manquant.")

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, "Format de fichier non autorisé.")

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(400, "Le fichier est vide.")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "Le fichier dépasse la limite de 10 Mo.")

    if extension == ".pdf":
        _validate_pdf(content)

    elif extension in {
        ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp"
    }:
        _validate_image(content)

    elif extension in {".xlsx", ".xlsm", ".docx", ".ods"}:
        _validate_zip_document(content, extension)

    elif extension == ".xml":
        _validate_xml(content)

    elif extension == ".xls":
        # Les anciens fichiers XLS sont des fichiers OLE Compound.
        if not content.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
            raise HTTPException(415, "Le fichier XLS n'est pas valide.")

    elif extension == ".xlsb":
        _validate_zip_document(content, extension)

    # CSV et TXT : l'encodage sera vérifié par le service d'extraction.
    await file.seek(0)
    return content