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
USER_C = "9b0a6f7e-5d3c-4c0e-8d57-2a1f0e6f3a11"
TOKEN_C = "fictitious-account-c-token"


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
        connection.execute(
            text("INSERT INTO m1_sessions (token_hash, user_id, expires_at) VALUES (:h, :u, :e)"),
            {"h": sha256(TOKEN_C.encode()).hexdigest(), "u": USER_C, "e": expires},
        )
        connection.execute(
            text("INSERT INTO m1_memberships (organization_id, user_id, role) VALUES (:o, :u, 'employee')"),
            {"o": ORG_A, "u": USER_C},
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


HEADERS_A = {"Authorization": f"Bearer {TOKEN_A}"}
HEADERS_B = {"Authorization": f"Bearer {TOKEN_B}"}
HEADERS_C = {"Authorization": f"Bearer {TOKEN_C}"}


def make_invoice(client, **extra):
    body = {
        "organization_id": ORG_A,
        "kind": "purchase",
        "status": "needs_review",
        "invoice_number": "FA-1",
        "invoice_date": "2026-11-01",
        "due_date": "2026-12-01",
        "counterparty_name": "Fournisseur fictif",
        "subtotal": "100",
        "tax_amount": "20",
        "total": "120",
    }
    body.update(extra)
    response = client.post("/invoices", headers=HEADERS_A, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_validated_invoice_is_locked(client):
    invoice = make_invoice(client)
    validated = client.patch(f"/invoices/{invoice['id']}", headers=HEADERS_A, json={"status": "validated"})
    assert validated.status_code == 200, validated.text
    assert validated.json()["status"] == "validated"
    assert validated.json()["validated_by"] == USER_A
    locked = client.patch(f"/invoices/{invoice['id']}", headers=HEADERS_A, json={"total": "999"})
    assert locked.status_code == 409


def test_reject_requires_reason_and_locks_the_invoice(client):
    invoice = make_invoice(client)
    assert client.post(f"/invoices/{invoice['id']}/reject", headers=HEADERS_A, json={"reason": "ab"}).status_code == 422
    rejected = client.post(f"/invoices/{invoice['id']}/reject", headers=HEADERS_A, json={"reason": "Facture illisible"})
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["status"] == "rejected"
    assert rejected.json()["rejection_reason"] == "Facture illisible"
    assert client.patch(f"/invoices/{invoice['id']}", headers=HEADERS_A, json={"notes": "x"}).status_code == 409
    assert client.post(f"/invoices/{invoice['id']}/reject", headers=HEADERS_A, json={"reason": "Encore"}).status_code == 409


def test_reopen_validated_invoice_is_audited(client):
    invoice = make_invoice(client)
    client.patch(f"/invoices/{invoice['id']}", headers=HEADERS_A, json={"status": "validated"})
    reopened = client.post(f"/invoices/{invoice['id']}/reopen", headers=HEADERS_A, json={"reason": "Erreur de TVA"})
    assert reopened.status_code == 200, reopened.text
    assert reopened.json()["status"] == "needs_review"
    assert reopened.json()["validated_by"] is None
    actions = [event["action"] for event in client.get(f"/invoices/{invoice['id']}/events", headers=HEADERS_A).json()]
    assert "invoice_validated" in actions
    assert "invoice_reopened" in actions


def test_invalid_transition_is_refused(client):
    draft = make_invoice(client, kind="sale", status="draft")
    assert client.patch(f"/invoices/{draft['id']}", headers=HEADERS_A, json={"status": "validated"}).status_code == 409


def test_member_without_processing_role_cannot_act(client):
    invoice = make_invoice(client)
    sale = make_invoice(client, kind="sale", status="issued", invoice_number="FV-9")
    assert client.post(f"/invoices/{invoice['id']}/reject", headers=HEADERS_C, json={"reason": "Non autorisé"}).status_code == 403
    assert client.get(f"/invoices/{invoice['id']}/events", headers=HEADERS_C).status_code == 403
    pay = client.post(
        f"/invoices/{sale['id']}/payments",
        headers=HEADERS_C,
        json={"amount": "10", "paid_at": "2026-11-30", "method": "Virement"},
    )
    assert pay.status_code == 403


def test_other_organization_cannot_reject_or_reopen(client):
    invoice = make_invoice(client)
    assert client.post(f"/invoices/{invoice['id']}/reject", headers=HEADERS_B, json={"reason": "Intrus"}).status_code == 403
    assert client.post(f"/invoices/{invoice['id']}/reopen", headers=HEADERS_B, json={"reason": "Intrus"}).status_code == 403