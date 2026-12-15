"""Module 1 supervision against one disposable PostgreSQL database.

Uses invented accounts only. Refuses a database name that contains 'prod'.
Deletes the rows it created. Does not change module 2 or module 3 code.
"""
import os
import sys
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text

ROOT = Path(__file__).resolve().parents[2]
M1 = ROOT / "backend/modules/acces-entreprises-supervision"
URL = os.environ["DATABASE_URL"]
if "prod" in URL.lower():
    raise SystemExit("Refus : DATABASE_URL ressemble à une base de production.")

engine = create_engine(URL)
if not inspect(engine).has_table("m3_invoices"):
    raise SystemExit("m3_invoices est absent : appliquer les migrations 1, 2 puis 3 sur cette base jetable.")

sys.path.insert(0, str(M1))
from app.main import app  # noqa: E402

created_users = []
created_orgs = []
created_invoices = []


def register(client, label):
    response = client.post(
        "/auth/register",
        json={
            "email": f"fiction-{label}-{uuid4()}@example.test",
            "password": "fictional-test-123456",
            "full_name": f"Fictif {label}",
        },
    )
    assert response.status_code == 201, response.text
    created_users.append(response.json()["user"]["id"])
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def cleanup():
    with engine.begin() as connection:
        for invoice_id in created_invoices:
            connection.execute(text("DELETE FROM m3_invoices WHERE id=:id"), {"id": invoice_id})
        for organization_id in created_orgs:
            connection.execute(text("DELETE FROM m1_invitations WHERE organization_id=:id"), {"id": organization_id})
            connection.execute(text("DELETE FROM m1_memberships WHERE organization_id=:id"), {"id": organization_id})
            connection.execute(text("DELETE FROM m1_organizations WHERE id=:id"), {"id": organization_id})
        for user_id in created_users:
            connection.execute(text("DELETE FROM m1_sessions WHERE user_id=:id"), {"id": user_id})
            connection.execute(text("DELETE FROM m1_users WHERE id=:id"), {"id": user_id})


try:
    with TestClient(app) as client:
        manager = register(client, "manager")
        accountant = register(client, "accountant")
        firm = client.post(
            "/organizations",
            headers=manager,
            json={"name": "Cabinet fictif probe", "kind": "accounting_firm"},
        )
        assert firm.status_code == 201, firm.text
        company = client.post(
            "/organizations",
            headers=accountant,
            json={"name": "Atelier fictif probe", "kind": "company"},
        )
        assert company.status_code == 201, company.text
        firm_id = firm.json()["id"]
        company_id = company.json()["id"]
        created_orgs.extend([firm_id, company_id])
        invitation = client.post(f"/organizations/{firm_id}/invitations", headers=manager)
        assert invitation.status_code == 201, invitation.text
        assert client.post(
            "/invitations/accept",
            headers=accountant,
            json={"token": invitation.json()["token"]},
        ).status_code == 200
        assert client.get(f"/organizations/{company_id}/members", headers=manager).status_code == 403
        created_invoices.extend([str(uuid4()), str(uuid4()), str(uuid4())])
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO m3_invoices (id, organization_id, kind, status, invoice_number, counterparty_name, currency, subtotal, tax_amount, total, paid_amount, extraction_mode, extracted_fields, notes, created_by, created_at, updated_at) "
                    "VALUES (:id, :org, 'purchase', :status, 'FICTION', 'Tiers fictif', 'MAD', 0, 0, 0, 0, 'manual', CAST('[]' AS json), 'probe', :user, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                ),
                [
                    {"id": created_invoices[0], "org": firm_id, "status": "needs_correction", "user": created_users[0]},
                    {"id": created_invoices[1], "org": firm_id, "status": "imported", "user": created_users[0]},
                    {"id": created_invoices[2], "org": company_id, "status": "paid", "user": created_users[1]},
                ],
            )
        cabinet = client.get("/supervision", headers=manager).json()
        atelier = client.get("/supervision", headers=accountant).json()
        assert [row for row in cabinet if row["organization_id"] == firm_id] == [
            {"organization_id": firm_id, "pending": 2, "needs_correction": 1}
        ]
        assert [row for row in cabinet if row["organization_id"] == company_id] == []
        assert any(row["organization_id"] == company_id and row["pending"] == 0 for row in atelier)
        members = client.get(f"/organizations/{firm_id}/members", headers=manager)
        assert members.status_code == 200, members.text
        assert {row["role"] for row in members.json()} == {"firm_manager", "accountant"}
        assert client.get(f"/organizations/{firm_id}/members", headers=accountant).status_code == 403
    print("MODULE1 SUPERVISION PROBE: ok")
finally:
    cleanup()
    engine.dispose()
