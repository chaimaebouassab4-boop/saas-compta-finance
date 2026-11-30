"""Exercise M1 identity and M2 upload against one PostgreSQL database.

Only invented accounts, a generated PDF and a dedicated STORAGE_PATH are used.
The records and file created by this probe are removed before it exits.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text


ROOT = Path(__file__).resolve().parents[2]
M1 = ROOT / "backend/modules/acces-entreprises-supervision"
M2 = ROOT / "backend/modules/traitement-factures"
STORAGE = Path(os.environ["STORAGE_PATH"]).resolve()
created_users = []
created_orgs = []
document_id = None
saved_path = None

sys.path.insert(0, str(M1))
from app.main import app as m1_app  # noqa: E402


def create_account_and_company(client, label):
    response = client.post(
        "/auth/register",
        json={
            "email": f"fiction-{uuid4()}@example.test",
            "password": "fictional-test-123456",
            "full_name": f"Fictif {label}",
        },
    )
    assert response.status_code == 201, response.text
    token = response.json()["access_token"]
    user_id = response.json()["user"]["id"]
    created_users.append(user_id)
    response = client.post(
        "/organizations",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": f"Entreprise fictive {label}", "kind": "company"},
    )
    assert response.status_code == 201, response.text
    organization_id = response.json()["id"]
    created_orgs.append(organization_id)
    return token, user_id, organization_id


def remove_probe_data(engine):
    global saved_path
    with engine.begin() as connection:
        if document_id:
            row = connection.execute(
                text("SELECT storage_path, organization_id, uploaded_by "
                     "FROM m2_documents WHERE id=:id"),
                {"id": document_id},
            ).one_or_none()
            if row and row.organization_id in created_orgs and row.uploaded_by in created_users:
                saved_path = Path(row.storage_path).resolve()
                connection.execute(text("DELETE FROM m2_documents WHERE id=:id"), {"id": document_id})
        for organization_id in created_orgs:
            connection.execute(
                text("DELETE FROM m1_memberships WHERE organization_id=:id"),
                {"id": organization_id},
            )
            connection.execute(
                text("DELETE FROM m1_organizations WHERE id=:id"),
                {"id": organization_id},
            )
        for user_id in created_users:
            connection.execute(text("DELETE FROM m1_sessions WHERE user_id=:id"), {"id": user_id})
            connection.execute(text("DELETE FROM m1_users WHERE id=:id"), {"id": user_id})
    if saved_path and saved_path.parent == STORAGE:
        saved_path.unlink(missing_ok=True)


engine = create_engine(os.environ["DATABASE_URL"])
try:
    with TestClient(m1_app) as client:
        token_a, user_a, org_a = create_account_and_company(client, "A")
        token_b, _, org_b = create_account_and_company(client, "B")

    # Separate process avoids collisions between the modules' `app` packages.
    code = """import io,json,sys
from fastapi.testclient import TestClient
from pypdf import PdfWriter
sys.path.insert(0,sys.argv[1])
from app.main import app
pdf=io.BytesIO(); writer=PdfWriter(); writer.add_blank_page(width=200,height=200); writer.write(pdf)
def upload(client,token,organization_id):
    return client.post('/invoices/upload',headers={'Authorization':'Bearer '+token},
        data={'organization_id':organization_id},
        files={'file':('fiction.pdf',pdf.getvalue(),'application/pdf')})
with TestClient(app) as client:
    allowed=upload(client,sys.argv[2],sys.argv[4])
    forbidden_a=upload(client,sys.argv[2],sys.argv[5])
    forbidden_b=upload(client,sys.argv[3],sys.argv[4])
    invalid=upload(client,'invalid-session',sys.argv[4])
    print(json.dumps({'allowed_status':allowed.status_code,
        'document_id':allowed.json().get('document_id'),
        'forbidden_a':forbidden_a.status_code,'forbidden_b':forbidden_b.status_code,
        'invalid_session':invalid.status_code,'allowed_body':allowed.text if allowed.status_code!=201 else ''}))
"""
    result = subprocess.run(
        [sys.executable, "-c", code, str(M2), token_a, token_b, org_a, org_b],
        env=os.environ.copy(), capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    outcome = json.loads(result.stdout.strip())
    document_id = outcome["document_id"]
    assert outcome["allowed_status"] == 201, outcome
    assert outcome["forbidden_a"] == outcome["forbidden_b"] == 403, outcome
    assert outcome["invalid_session"] == 401, outcome
    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT organization_id, uploaded_by, status FROM m2_documents WHERE id=:id"),
            {"id": document_id},
        ).one()
        assert (row.organization_id, row.uploaded_by, row.status) == (org_a, user_a, "uploaded")
        assert connection.scalar(text("SELECT count(*) FROM m2_documents WHERE organization_id=:id"),
                                 {"id": org_b}) == 0
    print("M1 to M2 upload: 201; cross-organization: 403/403; invalid session: 401")
finally:
    remove_probe_data(engine)
    engine.dispose()
