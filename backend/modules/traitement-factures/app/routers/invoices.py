
from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Document
from ..security.file_validation import validate_file
from ..services.file_service import save_file

router = APIRouter(
    prefix="/invoices",
    tags=["Invoices"]
)


# Identités fictives de développement uniquement
DEV_ORGANIZATION_ID = "00000000-0000-0000-0000-000000000001"
DEV_USER_ID = "00000000-0000-0000-0000-000000000002"


@router.post("/upload", status_code=201)
async def upload_invoice(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    content = await validate_file(file)

    saved = save_file(content)

    document = Document(
        organization_id=DEV_ORGANIZATION_ID,
        uploaded_by=DEV_USER_ID,
        filename=file.filename or "document.pdf",
        storage_path=saved["storage_path"],
        mime_type=file.content_type,
        file_size=saved["file_size"],
        file_hash=saved["file_hash"],
        status="uploaded"
    )

    try:
        db.add(document)
        db.commit()
        db.refresh(document)

    except Exception:
        db.rollback()

        import os
        if os.path.exists(saved["storage_path"]):
            os.remove(saved["storage_path"])

        raise

    return {
        "message": "Document déposé avec succès",
        "document_id": document.id,
        "filename": document.filename,
        "status": document.status
    }
