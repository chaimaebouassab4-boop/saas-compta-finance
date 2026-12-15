import os
import shutil
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.services import file_service


USER_A = "c57a142b-8c6c-4c7e-9956-f864927fc774"
USER_B = "38727ca3-ff03-4915-a010-815550bfc228"
ORG_A = "6d3e8245-f255-42b0-8d5f-cbc168c58f64"
ORG_B = "e70d5b39-f211-4bf3-aef0-7fa9af87a610"
TOKEN_A = "fictitious-account-a-token"
TOKEN_B = "fictitious-account-b-token"


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    expires = (datetime.now(timezone.utc) + timedelta(hours=1)).replace(tzinfo=None)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE m1_users (id TEXT PRIMARY KEY)"))
        connection.execute(text("CREATE TABLE m1_sessions (token_hash TEXT PRIMARY KEY, user_id TEXT, expires_at DATETIME)"))
        connection.execute(text("CREATE TABLE m1_memberships (organization_id TEXT, user_id TEXT, role TEXT, PRIMARY KEY (organization_id, user_id))"))
        connection.execute(text("INSERT INTO m1_users (id) VALUES (:a), (:b)"), {"a": USER_A, "b": USER_B})
        connection.execute(
            text("INSERT INTO m1_sessions (token_hash, user_id, expires_at) VALUES (:hash_a, :a, :expires), (:hash_b, :b, :expires)"),
            {
                "hash_a": sha256(TOKEN_A.encode()).hexdigest(),
                "hash_b": sha256(TOKEN_B.encode()).hexdigest(),
                "a": USER_A,
                "b": USER_B,
                "expires": expires,
            },
        )
        connection.execute(
            text("INSERT INTO m1_memberships (organization_id, user_id, role) VALUES (:org_a, :a, 'company_owner'), (:org_b, :b, 'company_owner')"),
            {"org_a": ORG_A, "org_b": ORG_B, "a": USER_A, "b": USER_B},
        )

    def test_db():
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = test_db
    storage_path = Path(__file__).parent / ".test_storage"
    monkeypatch.setattr(file_service, "STORAGE_PATH", storage_path)
    if storage_path.exists():
        shutil.rmtree(storage_path)
    with TestClient(app) as test_client:
        yield test_client, factory
    app.dependency_overrides.clear()
    engine.dispose()
    if storage_path.exists():
        shutil.rmtree(storage_path)


def pdf_bytes():
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def test_upload_uses_authenticated_identity_and_tenant(client):
    test_client, factory = client
    response = test_client.post(
        "/invoices/upload",
        headers={"Authorization": f"Bearer {TOKEN_A}"},
        data={"organization_id": ORG_A},
        files={"file": ("invoice.pdf", pdf_bytes(), "application/pdf")},
    )

    assert response.status_code == 201, response.text
    uploaded = response.json()
    
    document_id = uploaded["document"]["id"]
    with factory() as db:
        row = db.execute(
            text("""
            SELECT organization_id, uploaded_by
            FROM m2_documents
            WHERE id = :id
        """),
            {"id": document_id},
        ).one()
    assert row.organization_id == ORG_A
    assert row.uploaded_by == USER_A


def test_upload_rejects_another_users_organization(client):
    test_client, factory = client
    response = test_client.post(
        "/invoices/upload",
        headers={"Authorization": f"Bearer {TOKEN_A}"},
        data={"organization_id": ORG_B},
        files={"file": ("invoice.pdf", pdf_bytes(), "application/pdf")},
    )

    assert response.status_code == 403
    with factory() as db:
        assert db.scalar(text("SELECT COUNT(*) FROM m2_documents")) == 0


def test_upload_rejects_invalid_session(client):
    test_client, _ = client
    response = test_client.post(
        "/invoices/upload",
        headers={"Authorization": "Bearer expired-or-unknown-token"},
        data={"organization_id": ORG_A},
        files={"file": ("invoice.pdf", pdf_bytes(), "application/pdf")},
    )

    assert response.status_code == 401
