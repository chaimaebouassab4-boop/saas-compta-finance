from hashlib import sha256

from fastapi import Header, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session


def authenticated_user(db: Session, authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer ") or not authorization[7:]:
        raise HTTPException(401, "Authentification requise")
    token_hash = sha256(authorization[7:].encode()).hexdigest()
    user_id = db.execute(
        text(
            "SELECT user_id FROM m1_sessions "
            "WHERE token_hash = :token_hash AND expires_at > CURRENT_TIMESTAMP"
        ),
        {"token_hash": token_hash},
    ).scalar_one_or_none()
    if user_id is None:
        raise HTTPException(401, "Session invalide ou expirée")
    return user_id


def organization_role(db: Session, user_id: str, organization_id: str) -> str:
    role = db.execute(
        text(
            "SELECT role FROM m1_memberships "
            "WHERE user_id = :user_id AND organization_id = :organization_id"
        ),
        {"user_id": user_id, "organization_id": organization_id},
    ).scalar_one_or_none()
    if role is None:
        raise HTTPException(403, "Accès interdit à cette organisation")
    return role


def bearer(authorization: str | None = Header(default=None)) -> str | None:
    return authorization
