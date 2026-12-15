import hashlib
import uuid

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


TEST_USER_ID = str(uuid.uuid4())
TEST_ORGANIZATION_ID = str(uuid.uuid4())
OTHER_ORGANIZATION_ID = str(uuid.uuid4())

TEST_TOKEN = "test-token-for-automated-tests"
TEST_TOKEN_HASH = hashlib.sha256(
    TEST_TOKEN.encode("utf-8")
).hexdigest()



@pytest.fixture()
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    with engine.begin() as connection:
        connection.execute(text("""
            CREATE TABLE m1_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                expires_at DATETIME NOT NULL
            )
        """))

        connection.execute(text("""
            CREATE TABLE m1_memberships (
                organization_id TEXT NOT NULL,
                user_id TEXT NOT NULL
            )
        """))

        connection.execute(
            text("""
                INSERT INTO m1_sessions (
                    token_hash, user_id, expires_at
                )
                VALUES (
                    :token_hash, :user_id, '2999-01-01 00:00:00'
                )
            """),
            {
                "token_hash": TEST_TOKEN_HASH,
                "user_id": TEST_USER_ID,
            },
        )

        connection.execute(
            text("""
                INSERT INTO m1_memberships (
                    organization_id, user_id
                )
                VALUES (:organization_id, :user_id)
            """),
            {
                "organization_id": TEST_ORGANIZATION_ID,
                "user_id": TEST_USER_ID,
            },
        )

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()



@pytest.fixture()
def db(engine):
    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture()
def client(engine):
    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers():
    return {
        "Authorization": f"Bearer {TEST_TOKEN}"
    }


@pytest.fixture()
def organization_id():
    return TEST_ORGANIZATION_ID


@pytest.fixture()
def other_organization_id():
    return OTHER_ORGANIZATION_ID