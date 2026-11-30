
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Document
from ..security.file_validation import validate_file
from ..security.postgres_auth import OrganizationAccess, authenticated_user, require_organization_access
from ..services.file_service import get_file_path, save_file

router = APIRouter(
    prefix="/invoices",
    tags=["Invoices"]
)


@router.post("/upload", status_code=201)
async def upload_invoice(
    file: UploadFile = File(...),
    access: OrganizationAccess = Depends(require_organization_access),
    db: Session = Depends(get_db)
):

    content = await validate_file(file)

    saved = save_file(content)

    document = Document(
        organization_id=str(access.organization_id),
        uploaded_by=str(access.user_id),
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


@router.get("/documents/{document_id}/file")
def download_document(
    document_id: UUID,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    user_id = authenticated_user(db, authorization)
    document = db.get(Document, str(document_id))
    if not document:
        raise HTTPException(404, "Document introuvable")
    membership = db.execute(
        text(
            "SELECT 1 FROM m1_memberships "
            "WHERE organization_id = :organization_id AND user_id = :user_id"
        ),
        {"organization_id": document.organization_id, "user_id": str(user_id)},
    ).scalar_one_or_none()
    if membership is None:
        raise HTTPException(403, "Accès interdit à ce document")

    path = get_file_path(Path(document.storage_path).name)
    return FileResponse(path, media_type=document.mime_type, filename=document.filename)
