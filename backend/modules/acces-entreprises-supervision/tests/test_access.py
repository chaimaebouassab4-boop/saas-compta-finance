import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.main import app, db

@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE m3_invoices (id TEXT, organization_id TEXT, status TEXT)"))
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    def test_db():
        with factory() as session:
            yield session
    app.dependency_overrides[db] = test_db
    with TestClient(app) as test_client:
        test_client.engine = engine
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()

def account(client, email):
    response = client.post("/auth/register", json={"email": email, "password": "fictif-mot-de-passe", "full_name": "Compte fictif"})
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}

def organization(client, headers, name):
    response = client.post("/organizations", headers=headers, json={"name": name, "kind": "company"})
    assert response.status_code == 201, response.text
    return response.json()["id"]

def test_two_accounts_are_isolated_and_invitations_are_single_use(client):
    alice = account(client, "alice@example.test")
    bob = account(client, "bob@example.test")
    org_a = organization(client, alice, "Organisation A")
    org_b = organization(client, bob, "Organisation B")
    assert [o["id"] for o in client.get("/organizations", headers=alice).json()] == [org_a]
    assert [o["id"] for o in client.get("/organizations", headers=bob).json()] == [org_b]
    assert client.get(f"/organizations/{org_b}", headers=alice).status_code == 403
    assert client.get(f"/organizations/{org_a}/permissions", headers=alice).json() == {
        "manager": True,
        "processor": True,
        "role": "company_owner",
    }
    assert client.get(f"/organizations/{org_a}/permissions", headers=bob).status_code == 403
    assert client.get(f"/organizations/{org_a}/members", headers=bob).status_code == 403
    assert client.post(f"/organizations/{org_a}/invitations", headers=bob).status_code == 403
    assert [o["organization_id"] for o in client.get("/supervision", headers=alice).json()] == [org_a]
    invitation = client.post(f"/organizations/{org_a}/invitations", headers=alice).json()["token"]
    assert client.post("/invitations/accept", headers=bob, json={"token": invitation}).status_code == 200
    assert client.post("/invitations/accept", headers=bob, json={"token": invitation}).status_code == 400
    assert client.get(f"/organizations/{org_a}", headers=bob).status_code == 200
    assert client.post(f"/organizations/{org_a}/invitations", headers=bob).status_code == 403
    bob_id = client.get("/me", headers=bob).json()["id"]
    assert client.patch(f"/organizations/{org_a}/members/{bob_id}", headers=bob, json={"role": "company_owner"}).status_code == 403
    assert client.get(f"/organizations/{org_b}", headers=alice).status_code == 403

def test_authentication_and_logout(client):
    headers = account(client, "alice@example.test")
    assert client.get("/me").status_code == 401
    assert client.post("/auth/login", json={"email": "alice@example.test", "password": "wrong-password"}).status_code == 401
    assert client.get("/auth/session", headers=headers).status_code == 200
    assert client.post("/auth/logout", headers=headers).status_code == 204
    assert client.get("/auth/session", headers=headers).status_code == 401
    assert client.post("/auth/login", json={"email": "alice@example.test", "password": "fictif-mot-de-passe"}).status_code == 200

def test_supervision_counts_stay_inside_each_organization(client):
    nadia = account(client, "nadia.firm@example.test")
    karim = account(client, "karim.client@example.test")
    firm = client.post("/organizations", headers=nadia, json={"name": "Cabinet fictif", "kind": "accounting_firm"}).json()["id"]
    company = organization(client, karim, "Atelier fictif")
    with client.engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO m3_invoices (id, organization_id, status) VALUES "
                "('inv-1', :org, 'needs_correction'), ('inv-2', :org, 'imported'), ('inv-3', :org, 'paid')"
            ),
            {"org": firm},
        )
        connection.execute(
            text("INSERT INTO m3_invoices (id, organization_id, status) VALUES ('inv-4', :org, 'needs_correction')"),
            {"org": company},
        )
    assert client.get("/supervision", headers=nadia).json() == [
        {"organization_id": firm, "pending": 2, "needs_correction": 1}
    ]
    assert client.get("/supervision", headers=karim).json() == [
        {"organization_id": company, "pending": 1, "needs_correction": 1}
    ]
    assert client.get(f"/organizations/{company}/members", headers=nadia).status_code == 403
    assert client.get(f"/organizations/{firm}/members", headers=karim).status_code == 403

def test_firm_manager_lists_members_and_accountant_cannot(client):
    manager = account(client, "manager.fictif@example.test")
    accountant = account(client, "accountant.fictif@example.test")
    outsider = account(client, "outsider.fictif@example.test")
    firm = client.post("/organizations", headers=manager, json={"name": "Cabinet Horizon fictif", "kind": "accounting_firm"}).json()["id"]
    other = organization(client, outsider, "Entreprise hors cabinet")
    invitation = client.post(f"/organizations/{firm}/invitations", headers=manager)
    assert invitation.status_code == 201, invitation.text
    assert client.post("/invitations/accept", headers=accountant, json={"token": invitation.json()["token"]}).status_code == 200
    assert client.get(f"/organizations/{firm}/members", headers=accountant).status_code == 403
    listed = client.get(f"/organizations/{firm}/members", headers=manager)
    assert listed.status_code == 200, listed.text
    roles = {row["role"] for row in listed.json()}
    assert roles == {"firm_manager", "accountant"}
    accountant_id = next(row["id"] for row in listed.json() if row["role"] == "accountant")
    promoted = client.patch(
        f"/organizations/{firm}/members/{accountant_id}",
        headers=manager,
        json={"role": "firm_manager"},
    )
    assert promoted.status_code == 200, promoted.text
    assert promoted.json()["role"] == "firm_manager"
    assert client.get(f"/organizations/{other}/members", headers=manager).status_code == 403
    assert client.get(f"/organizations/{firm}", headers=outsider).status_code == 403
    assert client.get("/supervision", headers=outsider).json()[0]["organization_id"] == other
    assert all(row["organization_id"] != other for row in client.get("/supervision", headers=manager).json())

