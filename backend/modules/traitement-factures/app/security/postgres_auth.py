
from dataclasses import dataclass
from hashlib import sha256
from uuid import UUID

from fastapi import Depends, Form, Header, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import get_db


@dataclass(frozen=True)
class OrganizationAccess:
    organization_id: UUID
    user_id: UUID


def authenticated_user(
    db: Session,
    authorization: str | None
) -> UUID:

    # 1. Vérifier la présence du token
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authentification requise"
        )

    scheme, separator, token = authorization.partition(" ")

    if (
        scheme.lower() != "bearer"
        or not separator
        or not token.strip()
    ):
        raise HTTPException(
            status_code=401,
            detail="Token Bearer invalide"
        )

    # 2. Calculer le SHA-256 du token
    token_hash = sha256(
        token.strip().encode("utf-8")
    ).hexdigest()

    # 3. Vérifier la session dans la table du membre 1
    user_id = db.execute(
        text("""
            SELECT user_id
            FROM m1_sessions
            WHERE token_hash = :token_hash
            AND expires_at > CURRENT_TIMESTAMP
        """),
        {
            "token_hash": token_hash
        }
    ).scalar_one_or_none()

    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Session invalide ou expirée"
        )

    # Les identifiants du membre 1 sont des String(36)
    try:
        return UUID(str(user_id))
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Identifiant utilisateur invalide"
        )


def require_organization_access(
    organization_id: UUID = Form(...),
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db)
) -> OrganizationAccess:

    # 1. Authentifier l'utilisateur
    user_id = authenticated_user(db, authorization)

    # 2. Vérifier son appartenance à l'organisation
    is_member = db.execute(
        text("""
            SELECT 1
            FROM m1_memberships
            WHERE organization_id = :organization_id
            AND user_id = :user_id
        """),
        {
            "organization_id": str(organization_id),
            "user_id": str(user_id)
        }
    ).scalar_one_or_none()

    if is_member is None:
        raise HTTPException(
            status_code=403,
            detail="Accès interdit à cette organisation"
        )

    return OrganizationAccess(
        organization_id=organization_id,
        user_id=user_id
    )

def require_organization_access_query(
    organization_id: UUID = Query(...),
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db)
) -> OrganizationAccess:

    user_id = authenticated_user(db, authorization)

    is_member = db.execute(
        text("""
            SELECT 1
            FROM m1_memberships
            WHERE organization_id = :organization_id
            AND user_id = :user_id
        """),
        {
            "organization_id": str(organization_id),
            "user_id": str(user_id)
        }
    ).scalar_one_or_none()

    if is_member is None:
        raise HTTPException(
            status_code=403,
            detail="Accès interdit à cette organisation"
        )

    return OrganizationAccess(
        organization_id=organization_id,
        user_id=user_id
    )
    