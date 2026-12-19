from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.core.database import Base, get_db
from app.main import app
from app.models import *  # noqa


def test_saas_tenant_isolation_and_rbac(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path}/auth.db", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_db():
        db = Session()
        try:
            yield db
            db.commit()
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)
    try:
        a = client.post("/api/auth/register-tenant", json={
            "company_name": "Alpha Bricks", "slug": "alpha-bricks", "username": "owner_a",
            "password": "StrongPassword123!", "full_name": "Alpha Owner",
        })
        assert a.status_code == 200
        b = client.post("/api/auth/register-tenant", json={
            "company_name": "Beta Bricks", "slug": "beta-bricks", "username": "owner_b",
            "password": "StrongPassword123!", "full_name": "Beta Owner",
        })
        assert b.status_code == 200

        la = client.post("/api/auth/login", json={"tenant_slug": "alpha-bricks", "username": "owner_a", "password": "StrongPassword123!"})
        lb = client.post("/api/auth/login", json={"tenant_slug": "beta-bricks", "username": "owner_b", "password": "StrongPassword123!"})
        assert la.status_code == 200 and lb.status_code == 200

        token_a = la.json()["access_token"]
        token_b = lb.json()["access_token"]

        created = client.post("/api/parties/", json={"name": "Alpha Customer"}, headers={"Authorization": f"Bearer {token_a}"})
        assert created.status_code == 200

        a_parties = client.get("/api/parties/", headers={"Authorization": f"Bearer {token_a}"})
        b_parties = client.get("/api/parties/", headers={"Authorization": f"Bearer {token_b}"})
        assert [x["name"] for x in a_parties.json()] == ["Alpha Customer"]
        assert b_parties.json() == []

        unauth = client.get("/api/parties/")
        assert unauth.status_code == 401

        bad = client.post("/api/auth/login", json={"tenant_slug": "alpha-bricks", "username": "owner_a", "password": "wrong-password"})
        assert bad.status_code == 401

        user = client.post("/api/auth/users", json={"username": "clerk_a", "password": "AnotherStrong123!", "full_name": "Alpha Clerk", "role": "clerk"}, headers={"Authorization": f"Bearer {token_a}"})
        assert user.status_code == 200
        membership_id = user.json()["membership_id"]

        # A clerk can read parties but cannot create a new user.
        clerk_login = client.post("/api/auth/login", json={"tenant_slug": "alpha-bricks", "username": "clerk_a", "password": "AnotherStrong123!"})
        assert clerk_login.status_code == 200
        clerk_token = clerk_login.json()["access_token"]
        assert client.get("/api/parties/", headers={"Authorization": f"Bearer {clerk_token}"}).status_code == 200
        denied = client.post("/api/auth/users", json={"username": "x_user", "password": "AnotherStrong123!", "full_name": "X", "role": "viewer"}, headers={"Authorization": f"Bearer {clerk_token}"})
        assert denied.status_code == 403

        promoted = client.patch(f"/api/auth/users/{membership_id}/role", json={"role": "manager"}, headers={"Authorization": f"Bearer {token_a}"})
        assert promoted.status_code == 200

        custom = client.post("/api/auth/roles", json={"name": "brick_auditor", "description": "Read-only custom role", "permissions": ["parties.read", "reports.read"]}, headers={"Authorization": f"Bearer {token_a}"})
        assert custom.status_code == 200
        assert set(custom.json()["permissions"]) == {"parties.read", "reports.read"}

        changed = client.post("/api/auth/change-password", json={"current_password": "StrongPassword123!", "new_password": "NewStrongPassword456!"}, headers={"Authorization": f"Bearer {token_a}"})
        assert changed.status_code == 200
        old_login = client.post("/api/auth/login", json={"tenant_slug": "alpha-bricks", "username": "owner_a", "password": "StrongPassword123!"})
        new_login = client.post("/api/auth/login", json={"tenant_slug": "alpha-bricks", "username": "owner_a", "password": "NewStrongPassword456!"})
        assert old_login.status_code == 401 and new_login.status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_user_lifecycle_is_audited(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path}/audit.db", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    def override_db():
        db = Session()
        try:
            yield db
            db.commit()
        finally:
            db.close()
    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)
    try:
        r = client.post('/api/auth/register-tenant', json={'company_name':'Audit Bricks','slug':'audit-bricks','username':'owner','password':'StrongPassword123!','full_name':'Owner'})
        token = client.post('/api/auth/login', json={'tenant_slug':'audit-bricks','username':'owner','password':'StrongPassword123!'}).json()['access_token']
        h={'Authorization':f'Bearer {token}'}
        created=client.post('/api/auth/users',json={'username':'cashier','password':'AnotherStrong123!','full_name':'Cashier','role':'cashier'},headers=h)
        mid=created.json()['membership_id']
        assert client.patch(f'/api/auth/users/{mid}/role',json={'role':'viewer'},headers=h).status_code==200
        assert client.delete(f'/api/auth/users/{mid}',headers=h).status_code==200
        logs=client.get('/api/auth/audit-log',headers=h)
        assert logs.status_code==200
        details=' '.join((x.get('details') or '') for x in logs.json())
        assert 'Created user cashier' in details
        assert 'Role changed' in details
        assert 'Deactivated user cashier' in details
    finally:
        app.dependency_overrides.clear()
