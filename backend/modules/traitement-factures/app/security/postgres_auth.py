from dataclasses import dataclass
from hashlib import sha256
from uuid import UUID

from fastapi import Depends, Form, Header, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import get_db


@dataclass(frozen=True)
class OrganizationAccess:
    organization_id: UUID
    user_id: UUID


def authenticated_user(db: Session, authorization: str | None) -> UUID:
    if not authorization or not authorization.startswith("Bearer ") or not authorization[7:]:
        raise HTTPException(401, "Authentification requise")

    token_hash = sha256(authorization[7:].encode()).hexdigest()
    user_id = db.execute(
        text(
            "SELECT u.id FROM m1_sessions s "
            "JOIN m1_users u ON u.id = s.user_id "
            "WHERE s.token_hash = :token_hash AND s.expires_at > CURRENT_TIMESTAMP"
        ),
        {"token_hash": token_hash},
    ).scalar_one_or_none()
    if user_id is None:
        raise HTTPException(401, "Session invalide ou expirée")

    return UUID(user_id)


def require_organization_access(
    organization_id: UUID = Form(...),
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> OrganizationAccess:
    user_id = authenticated_user(db, authorization)
    is_member = db.execute(
        text(
            "SELECT 1 FROM m1_memberships "
            "WHERE organization_id = :organization_id AND user_id = :user_id"
        ),
        {"organization_id": str(organization_id), "user_id": str(user_id)},
    ).scalar_one_or_none()
    if is_member is None:
        raise HTTPException(403, "Accès interdit à cette organisation")

    return OrganizationAccess(organization_id=organization_id, user_id=user_id)
