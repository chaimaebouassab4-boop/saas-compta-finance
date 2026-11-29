
from io import BytesIO
from pathlib import Path

from fastapi import HTTPException, UploadFile
from pypdf import PdfReader
from pypdf.errors import PdfReadError


MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 Mo

ALLOWED_EXTENSION = ".pdf"
ALLOWED_MIME_TYPE = "application/pdf"
PDF_SIGNATURE = b"%PDF-"


async def validate_file(file: UploadFile) -> bytes:
    """
    Vérifie un fichier PDF avant son stockage.

    Contrôles :
    - Extension
    - Type MIME
    - Taille maximale
    - Signature PDF
    - Structure du document PDF
    """

    # 1. Vérifier le nom et l'extension
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Nom de fichier manquant"
        )

    extension = Path(file.filename).suffix.lower()

    if extension != ALLOWED_EXTENSION:
        raise HTTPException(
            status_code=415,
            detail="Seuls les fichiers PDF sont autorisés"
        )

    # 2. Vérifier le type MIME
    if file.content_type != ALLOWED_MIME_TYPE:
        raise HTTPException(
            status_code=415,
            detail="Type MIME non autorisé"
        )

    # 3. Lire le fichier avec une limite de taille
    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Le fichier est vide"
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Le fichier dépasse la limite de 10 Mo"
        )

    # 4. Vérifier la signature réelle du PDF
    if not content.startswith(PDF_SIGNATURE):
        raise HTTPException(
            status_code=415,
            detail="Le contenu du fichier n'est pas un PDF valide"
        )

    # 5. Vérifier la structure du PDF
    try:
        reader = PdfReader(BytesIO(content), strict=True)

        if reader.is_encrypted:
            raise HTTPException(
                status_code=400,
                detail="Les PDF protégés par mot de passe ne sont pas acceptés"
            )

        if len(reader.pages) == 0:
            raise HTTPException(
                status_code=400,
                detail="Le PDF ne contient aucune page"
            )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Le fichier PDF est endommagé ou illisible"
        )

    # 6. Remettre le fichier à sa position initiale
    await file.seek(0)

    return content
