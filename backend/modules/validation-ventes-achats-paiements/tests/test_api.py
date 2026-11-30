import os
from datetime import datetime, timedelta, timezone
from hashlib import sha256

os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


USER_A = "c57a142b-8c6c-4c7e-9956-f864927fc774"
USER_B = "38727ca3-ff03-4915-a010-815550bfc228"
ORG_A = "6d3e8245-f255-42b0-8d5f-cbc168c58f64"
ORG_B = "e70d5b39-f211-4bf3-aef0-7fa9af87a610"
TOKEN_A = "fictitious-account-a-token"
TOKEN_B = "fictitious-account-b-token"


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    expires = (datetime.now(timezone.utc) + timedelta(hours=1)).replace(tzinfo=None)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE m1_sessions (token_hash TEXT PRIMARY KEY, user_id TEXT, expires_at DATETIME)"))
        connection.execute(text("CREATE TABLE m1_memberships (organization_id TEXT, user_id TEXT, role TEXT, PRIMARY KEY (organization_id, user_id))"))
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
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def test_invoice_review_payments_and_tenant_isolation(client):
    headers_a = {"Authorization": f"Bearer {TOKEN_A}"}
    headers_b = {"Authorization": f"Bearer {TOKEN_B}"}
    created = client.post(
        "/invoices",
        headers=headers_a,
        json={
            "organization_id": ORG_A,
            "kind": "sale",
            "status": "issued",
            "invoice_number": "FV-TEST",
            "invoice_date": "2026-11-01",
            "due_date": "2026-12-01",
            "counterparty_name": "Client fictif",
            "subtotal": "100",
            "tax_amount": "20",
            "total": "120",
        },
    )
    assert created.status_code == 201, created.text
    invoice = created.json()

    assert client.get(f"/invoices?organization_id={ORG_A}", headers=headers_a).json() == [invoice]
    assert client.get(f"/invoices?organization_id={ORG_A}", headers=headers_b).status_code == 403
    assert client.post(
        "/invoices",
        headers=headers_a,
        json={"organization_id": ORG_B, "kind": "purchase"},
    ).status_code == 403

    payment = client.post(
        f"/invoices/{invoice['id']}/payments",
        headers=headers_a,
        json={"amount": "30", "paid_at": "2026-11-30", "method": "Virement"},
    )
    assert payment.status_code == 201, payment.text
    assert payment.json()["paid_amount"] == 30
    assert payment.json()["status"] == "partially_paid"
    assert client.patch(
        f"/invoices/{invoice['id']}",
        headers=headers_a,
        json={"status": "paid"},
    ).status_code == 422
    assert client.post(
        "/invoices",
        headers=headers_a,
        json={"organization_id": ORG_A, "kind": "sale", "status": "paid"},
    ).status_code == 422

    assert client.get(f"/invoices/{invoice['id']}/events", headers=headers_a).status_code == 200
    assert client.get(f"/invoices/{invoice['id']}/events", headers=headers_b).status_code == 403
    assert client.post(
        f"/invoices/{invoice['id']}/payments",
        headers=headers_a,
        json={"amount": "1000", "paid_at": "2026-11-30", "method": "Virement"},
    ).status_code == 422
