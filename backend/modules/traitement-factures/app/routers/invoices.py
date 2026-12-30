import traceback
import mimetypes
from pathlib import Path
from uuid import UUID
from datetime import datetime

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Header,
    HTTPException,
    UploadFile,
)
from fastapi.responses import FileResponse
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Document, ExtractedInvoice
from ..security.file_validation import validate_file
from ..security.postgres_auth import (
    OrganizationAccess,
    authenticated_user,
    require_organization_access,
    require_organization_access_query,
)
from ..services.file_service import (
    delete_file,
    get_file_path,
    save_file,
)
from ..services.ocr_service import extract_document_content
from ..services.invoice_parser import extract_invoice_fields
from ..services.duplicate_service import (
    calculate_bytes_hash,
    check_duplicate,
)


router = APIRouter(prefix="/invoices", tags=["Invoices"])


@router.post("/upload", status_code=201)
async def upload_invoice(
    file: UploadFile = File(...),
    access: OrganizationAccess = Depends(require_organization_access),
    db: Session = Depends(get_db),
):
    original_filename = Path(file.filename or "").name

    if not original_filename:
        raise HTTPException(400, "Nom de fichier manquant.")

    extension = Path(original_filename).suffix.lower()

    # 1. Validation du fichier.
    content = await validate_file(file)

    # 2. Calcul du hash avant stockage.
    file_hash = calculate_bytes_hash(content)

    # 3. Enregistrement privé du fichier.
    try:
        saved = save_file(content, extension)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(500, str(exc)) from exc

    try:
        # 4. Extraction du contenu.
        mime_type = (
            file.content_type
            or mimetypes.guess_type(original_filename)[0]
            or "application/octet-stream"
        )

        extraction = extract_document_content(
            file_path=saved["storage_path"],
            filename=original_filename,
            mime_type=mime_type,
        )

        # 5. Extraction des champs comptables.
        fields = extract_invoice_fields(extraction["text"])

        # 6. Vérification des doublons dans cette organisation.
        duplicate = check_duplicate(
            db=db,
            organization_id=str(access.organization_id),
            file_hash=file_hash,
            supplier_name=fields["supplier_name"],
            invoice_number=fields["invoice_number"],
        )

        if duplicate["is_duplicate"]:
            existing = duplicate["existing_document"]

            raise HTTPException(
                status_code=409,
                detail={
                    "message": "Cette facture semble déjà exister.",
                    "reason": duplicate["reason"],
                    "existing_document_id": existing.id,
                },
            )

        # 7. Création du document.
        document = Document(
            organization_id=str(access.organization_id),
            uploaded_by=str(access.user_id),
            filename=original_filename,
            storage_path=saved["storage_path"],
            mime_type=mime_type,
            file_size=saved["file_size"],
            file_hash=file_hash,
            status="processed",
        )

        db.add(document)
        db.flush()

        # 8. Enregistrement des données extraites.
        invoice = ExtractedInvoice(
            document_id=document.id,
            supplier_name=fields["supplier_name"],
            invoice_number=fields["invoice_number"],
            invoice_date=(
                datetime.strptime(fields["invoice_date"], "%Y-%m-%d")
                if fields["invoice_date"]
                else None
            ),
            total_ht=fields["total_ht"],
            vat_amount=fields["vat_amount"],
            total_ttc=fields["total_ttc"],
            confidence_score=fields["confidence_score"],
        )

        db.add(invoice)
        db.commit()

        db.refresh(document)
        db.refresh(invoice)

        return {
            "message": "Facture déposée et traitée avec succès.",

            # Format utilisé directement par le frontend M2
            "document_id": str(document.id),
            "filename": document.filename,
            "status": document.status,

            # Informations du document
            "document": {
                "id": str(document.id),
                "filename": document.filename,
                "file_size": document.file_size,
                "mime_type": document.mime_type,
                "status": document.status,
            },

            # Résultats OCR
            "extraction": {
                "supplier_name": invoice.supplier_name,
                "invoice_number": invoice.invoice_number,
                "invoice_date": (
                    invoice.invoice_date.isoformat()
                    if invoice.invoice_date else None
                ),
                "total_ht": (
                    str(invoice.total_ht)
                    if invoice.total_ht is not None else None
                ),
                "vat_amount": (
                    str(invoice.vat_amount)
                    if invoice.vat_amount is not None else None
                ),
                "total_ttc": (
                    str(invoice.total_ttc)
                    if invoice.total_ttc is not None else None
                ),
                "method": extraction["method"],
            },
        }

    except HTTPException:
        db.rollback()
        delete_file(saved["storage_path"])
        raise

    except Exception as exc:
        traceback.print_exc()
        db.rollback()
        delete_file(saved["storage_path"])
        raise HTTPException(
            status_code=500,
            detail="Erreur pendant le traitement de la facture.",
        ) from exc

@router.get("")
def list_documents(
    access: OrganizationAccess = Depends(
        require_organization_access_query
    ),
    db: Session = Depends(get_db),
):
    # Récupérer les documents de l'organisation
    # avec leurs informations extraites par OCR.
    statement = (
        select(Document, ExtractedInvoice)
        .outerjoin(
            ExtractedInvoice,
            ExtractedInvoice.document_id == Document.id
        )
        .where(
            Document.organization_id == str(access.organization_id)
        )
        .order_by(Document.created_at.desc())
    )

    rows = db.execute(statement).all()

    results = []

    for document, invoice in rows:
        results.append({
            "document_id": document.id,
            "filename": document.filename,
            "status": document.status,
            "created_at": (
                document.created_at.isoformat()
                if document.created_at else None
            ),
            "extraction": {
                "supplier_name": (
                    invoice.supplier_name if invoice else None
                ),
                "invoice_number": (
                    invoice.invoice_number if invoice else None
                ),
                "invoice_date": (
                    invoice.invoice_date.isoformat()
                    if invoice and invoice.invoice_date else None
                ),
                "total_ht": (
                    float(invoice.total_ht)
                    if invoice and invoice.total_ht is not None else None
                ),
                "vat_amount": (
                    float(invoice.vat_amount)
                    if invoice and invoice.vat_amount is not None else None
                ),
                "total_ttc": (
                    float(invoice.total_ttc)
                    if invoice and invoice.total_ttc is not None else None
                ),
            },
        })

    return results


@router.get("/documents/{document_id}/file")
def download_document(
    document_id: UUID,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    # 1. Vérifier l'identité de l'utilisateur.
    user_id = authenticated_user(db, authorization)

    # 2. Récupérer le document.
    document = db.get(Document, str(document_id))

    if document is None:
        raise HTTPException(404, "Document introuvable.")

    # 3. Vérifier l'appartenance à l'organisation.
    membership = db.execute(
        text("""
            SELECT 1
            FROM m1_memberships
            WHERE organization_id = :organization_id
              AND user_id = :user_id
        """),
        {
            "organization_id": document.organization_id,
            "user_id": str(user_id),
        },
    ).scalar_one_or_none()

    if membership is None:
        raise HTTPException(
            403,
            "Accès interdit à ce document.",
        )

    # 4. Récupérer le fichier dans le stockage privé.
    try:
        path = get_file_path(Path(document.storage_path).name)
    except (FileNotFoundError, ValueError):
        raise HTTPException(
            404,
            "Fichier introuvable dans le stockage.",
        )

    # 5. Télécharger avec le vrai type MIME.
    return FileResponse(
        path=path,
        media_type=document.mime_type,
        filename=Path(document.filename).name,
    )