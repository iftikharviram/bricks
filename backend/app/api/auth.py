from __future__ import annotations

from datetime import datetime, timedelta
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_refresh_token,
    require_auth,
    require_permission,
    verify_password,
)
from app.core.database import get_db, set_db_tenant
from app.core.auth import set_auth_context
from app.models.user import User, AuditLog
from app.models.tenant import Tenant, Role, Permission, RolePermission, Membership, RefreshToken
from app.seeds.chart_of_accounts import seed_chart_of_accounts
from app.core.time import utcnow
from app.services.saas_service import activate_subscription

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

PERMISSIONS = {
    "parties.read": "View parties",
    "parties.write": "Create and modify parties",
    "labour.read": "View labour and khata",
    "labour.write": "Manage labour and settlements",
    "production.read": "View production",
    "production.write": "Manage production and bhatta",
    "accounting.read": "View accounting and cash book",
    "accounting.write": "Create and modify accounting entries",
    "expenses.read": "View expenses",
    "expenses.write": "Manage expenses",
    "employees.read": "View employees",
    "employees.write": "Manage employees",
    "sales.read": "View sales and purchases",
    "sales.write": "Manage sales and purchases",
    "inventory.read": "View inventory",
    "inventory.write": "Manage inventory",
    "payroll.read": "View payroll",
    "payroll.write": "Process payroll",
    "payments.read": "View payments",
    "payments.write": "Record payments",
    "reports.read": "View reports",
    "users.read": "View tenant users",
    "users.write": "Manage tenant users and roles",
    "settings.write": "Manage tenant settings",
}

ROLE_PERMISSIONS = {
    "owner": list(PERMISSIONS),
    "admin": list(PERMISSIONS),
    "accountant": [k for k in PERMISSIONS if k in {"parties.read", "parties.write", "accounting.read", "accounting.write", "expenses.read", "expenses.write", "sales.read", "sales.write", "inventory.read", "payments.read", "payments.write", "reports.read", "labour.read", "payroll.read"}],
    "manager": [k for k in PERMISSIONS if k.endswith(".read") or k in {"production.write", "labour.write", "sales.write", "inventory.write", "expenses.write", "payments.write"}],
    "clerk": [k for k in PERMISSIONS if k in {"parties.read", "parties.write", "labour.read", "labour.write", "production.read", "production.write", "sales.read", "sales.write", "inventory.read", "inventory.write", "expenses.read", "expenses.write", "reports.read"}],
    "cashier": ["parties.read", "payments.read", "payments.write", "sales.read", "reports.read", "accounting.read"],
    "hr": ["employees.read", "employees.write", "payroll.read", "payroll.write", "parties.read", "reports.read"],
    "production": ["labour.read", "labour.write", "production.read", "production.write", "inventory.read", "inventory.write", "reports.read"],
    "viewer": [k for k in PERMISSIONS if k.endswith(".read")],
}


class TenantSignup(BaseModel):
    company_name: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=3, max_length=80, pattern=r"^[a-z0-9][a-z0-9-]+[a-z0-9]$")
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)


class LoginRequest(BaseModel):
    tenant_slug: str
    username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: str


class RoleUpdateRequest(BaseModel):
    role: str


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10, max_length=128)


@router.post("/register-tenant")
def register_tenant(data: TenantSignup, db: Session = Depends(get_db)):
    if db.query(Tenant).filter(Tenant.slug == data.slug).first():
        raise HTTPException(409, "Company slug already exists")
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(409, "Username already exists")

    tenant = Tenant(name=data.company_name, slug=data.slug, plan="all_features")
    db.add(tenant)
    db.flush()
    set_db_tenant(db, tenant.id)
    set_auth_context(tenant.id, None)

    permissions = {}
    for code, description in PERMISSIONS.items():
        permission = db.query(Permission).filter(Permission.code == code).first()
        if not permission:
            permission = Permission(code=code, description=description)
            db.add(permission)
            db.flush()
        permissions[code] = permission

    roles = {}
    for role_name, codes in ROLE_PERMISSIONS.items():
        role = Role(tenant_id=tenant.id, name=role_name, is_system=True)
        db.add(role)
        db.flush()
        roles[role_name] = role
        for code in codes:
            db.add(RolePermission(tenant_id=tenant.id, role_id=role.id, permission_id=permissions[code].id))

    user = User(username=data.username, password_hash=hash_password(data.password), full_name=data.full_name)
    db.add(user)
    db.flush()
    membership = Membership(tenant_id=tenant.id, user_id=user.id, role_id=roles["owner"].id)
    db.add(membership)
    db.flush()

    seed_chart_of_accounts(db)
    # Every new company receives the complete ERP and a fixed-fee trial.
    activate_subscription(db, tenant.id, trial=True)
    db.add(AuditLog(tenant_id=tenant.id, user_id=user.id, action="create", entity_type="tenant", entity_id=tenant.id, details="Tenant registered"))
    db.flush()
    return {"tenant_id": tenant.id, "tenant_slug": tenant.slug, "user_id": user.id, "message": "Tenant created successfully"}


@router.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    tenant = db.query(Tenant).filter(Tenant.slug == data.tenant_slug, Tenant.is_active.is_(True)).first()
    user = db.query(User).filter(User.username == data.username, User.is_active.is_(True)).first()
    if not tenant or not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid company, username, or password")
    membership = db.query(Membership).filter(Membership.tenant_id == tenant.id, Membership.user_id == user.id, Membership.is_active.is_(True)).first()
    if not membership:
        raise HTTPException(status_code=403, detail="User is not a member of this company")

    access = create_access_token(user.id, tenant.id, membership.role_id)
    refresh = create_refresh_token()
    db.add(RefreshToken(user_id=user.id, tenant_id=tenant.id, token_hash=hash_refresh_token(refresh), expires_at=utcnow() + timedelta(days=30)))
    set_auth_context(tenant.id, user.id)
    db.add(AuditLog(tenant_id=tenant.id, user_id=user.id, action="login", entity_type="user", entity_id=user.id, details="Successful login"))
    role = db.query(Role).filter(Role.id == membership.role_id, Role.tenant_id == tenant.id).first()
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer", "expires_in": 60 * 30, "tenant_id": tenant.id, "role": role.name if role else None}


@router.post("/refresh")
def refresh(data: RefreshRequest, db: Session = Depends(get_db)):
    row = db.query(RefreshToken).filter(RefreshToken.token_hash == hash_refresh_token(data.refresh_token), RefreshToken.revoked_at.is_(None)).first()
    if not row or row.expires_at <= utcnow():
        raise HTTPException(401, "Invalid or expired refresh token")
    membership = db.query(Membership).filter(Membership.user_id == row.user_id, Membership.tenant_id == row.tenant_id, Membership.is_active.is_(True)).first()
    user = db.get(User, row.user_id)
    tenant = db.get(Tenant, row.tenant_id)
    if not membership or not user or not user.is_active or not tenant or not tenant.is_active:
        raise HTTPException(401, "Account or company is inactive")
    row.revoked_at = utcnow()
    new_refresh = create_refresh_token()
    db.add(RefreshToken(user_id=user.id, tenant_id=tenant.id, token_hash=hash_refresh_token(new_refresh), expires_at=utcnow() + timedelta(days=30)))
    return {"access_token": create_access_token(user.id, tenant.id, membership.role_id), "refresh_token": new_refresh, "token_type": "bearer", "expires_in": 60 * 30}


@router.post("/logout")
def logout(data: RefreshRequest, db: Session = Depends(get_db), auth=Depends(require_auth)):
    row = db.query(RefreshToken).filter(RefreshToken.token_hash == hash_refresh_token(data.refresh_token)).first()
    if row and row.user_id == auth[0].id and row.tenant_id == auth[1].tenant_id:
        row.revoked_at = utcnow()
    return {"message": "Logged out"}


@router.get("/me")
def me(db: Session = Depends(get_db), auth=Depends(require_auth)):
    user, membership = auth
    role = db.query(Role).filter(Role.id == membership.role_id, Role.tenant_id == membership.tenant_id).first()
    return {"id": user.id, "username": user.username, "full_name": user.full_name, "tenant_id": membership.tenant_id, "role": role.name if role else None, "is_platform_admin": user.is_platform_admin}


@router.get("/me/permissions")
def my_permissions(db: Session = Depends(get_db), auth=Depends(require_auth)):
    role = db.query(Role).filter(Role.id == auth[1].role_id, Role.tenant_id == auth[1].tenant_id).first()
    if not role:
        return {"role": None, "permissions": []}
    codes = db.query(Permission.code).join(RolePermission, RolePermission.permission_id == Permission.id).filter(
        RolePermission.role_id == role.id, RolePermission.tenant_id == auth[1].tenant_id
    ).order_by(Permission.code).all()
    return {"role": role.name, "permissions": [c[0] for c in codes]}


@router.get("/users", dependencies=[Depends(require_permission("users.read"))])
def list_users(db: Session = Depends(get_db), auth=Depends(require_auth)):
    tenant_id = auth[1].tenant_id
    rows = db.query(Membership).filter(Membership.tenant_id == tenant_id, Membership.is_active.is_(True)).all()
    return [{"membership_id": m.id, "user_id": m.user_id, "username": m.user.username, "full_name": m.user.full_name, "role": db.query(Role).filter(Role.id == m.role_id, Role.tenant_id == tenant_id).first().name} for m in rows]


@router.post("/users", dependencies=[Depends(require_permission("users.write"))])
def create_user(data: CreateUserRequest, db: Session = Depends(get_db), auth=Depends(require_auth)):
    tenant_id = auth[1].tenant_id
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(409, "Username already exists")
    role = db.query(Role).filter(Role.tenant_id == tenant_id, Role.name == data.role, Role.is_active.is_(True)).first()
    if not role:
        raise HTTPException(400, "Invalid role")
    user = User(username=data.username, password_hash=hash_password(data.password), full_name=data.full_name)
    db.add(user)
    db.flush()
    membership = Membership(tenant_id=tenant_id, user_id=user.id, role_id=role.id)
    db.add(membership)
    db.flush()
    db.add(AuditLog(tenant_id=tenant_id, user_id=auth[0].id, action="create", entity_type="user", entity_id=user.id, details=f"Created user {user.username} with role {role.name}"))
    db.flush()
    return {"id": user.id, "membership_id": membership.id, "message": "User created"}


@router.get("/audit-log", dependencies=[Depends(require_permission("users.read"))])
def audit_log(entity_type: str | None = None, db: Session = Depends(get_db), auth=Depends(require_auth)):
    stmt = db.query(AuditLog).filter(AuditLog.tenant_id == auth[1].tenant_id)
    if entity_type:
        stmt = stmt.filter(AuditLog.entity_type == entity_type)
    return stmt.order_by(AuditLog.created_at.desc()).limit(100).all()


@router.patch("/users/{membership_id}/role", dependencies=[Depends(require_permission("users.write"))])
def update_user_role(membership_id: int, data: RoleUpdateRequest, db: Session = Depends(get_db), auth=Depends(require_auth)):
    membership = db.query(Membership).filter(Membership.id == membership_id, Membership.tenant_id == auth[1].tenant_id, Membership.is_active.is_(True)).first()
    if not membership:
        raise HTTPException(404, "Membership not found")
    role = db.query(Role).filter(Role.tenant_id == auth[1].tenant_id, Role.name == data.role, Role.is_active.is_(True)).first()
    if not role:
        raise HTTPException(400, "Invalid role")
    if membership.user_id == auth[0].id and role.name != "owner":
        raise HTTPException(400, "Owner cannot remove their own owner role")
    old_role = db.query(Role).filter(Role.id == membership.role_id, Role.tenant_id == auth[1].tenant_id).first()
    membership.role_id = role.id
    db.flush()
    db.add(AuditLog(tenant_id=auth[1].tenant_id, user_id=auth[0].id, action="update", entity_type="membership", entity_id=membership.id, details=f"Role changed from {old_role.name if old_role else "unknown"} to {role.name}"))
    db.flush()
    return {"membership_id": membership.id, "role": role.name, "message": "Role updated"}


@router.delete("/users/{membership_id}", dependencies=[Depends(require_permission("users.write"))])
def deactivate_user(membership_id: int, db: Session = Depends(get_db), auth=Depends(require_auth)):
    membership = db.query(Membership).filter(Membership.id == membership_id, Membership.tenant_id == auth[1].tenant_id).first()
    if not membership:
        raise HTTPException(404, "Membership not found")
    if membership.user_id == auth[0].id:
        raise HTTPException(400, "You cannot deactivate your own account")
    membership.is_active = False
    user = db.get(User, membership.user_id)
    if user:
        user.is_active = False
    db.add(AuditLog(tenant_id=auth[1].tenant_id, user_id=auth[0].id, action="deactivate", entity_type="user", entity_id=membership.user_id, details=f"Deactivated user {user.username if user else membership.user_id}"))
    db.flush()
    return {"message": "User deactivated"}


@router.post("/change-password")
def change_password(data: PasswordChangeRequest, db: Session = Depends(get_db), auth=Depends(require_auth)):
    user = auth[0]
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    user.password_hash = hash_password(data.new_password)
    # Revoke all refresh tokens so an old session cannot be reused after a password change.
    db.query(RefreshToken).filter(RefreshToken.user_id == user.id).update({RefreshToken.revoked_at: utcnow()})
    db.flush()
    return {"message": "Password changed. Please log in again."}


class RoleCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    description: str | None = Field(default=None, max_length=250)
    permissions: list[str] = Field(default_factory=list)


@router.get("/permissions", dependencies=[Depends(require_permission("users.read"))])
def list_permissions(db: Session = Depends(get_db)):
    return [{"code": p.code, "description": p.description} for p in db.query(Permission).order_by(Permission.code).all()]


@router.get("/roles", dependencies=[Depends(require_permission("users.read"))])
def list_roles(db: Session = Depends(get_db), auth=Depends(require_auth)):
    roles = db.query(Role).filter(Role.tenant_id == auth[1].tenant_id, Role.is_active.is_(True)).order_by(Role.name).all()
    result = []
    for role in roles:
        perms = db.query(Permission).join(RolePermission).filter(RolePermission.role_id == role.id, RolePermission.tenant_id == auth[1].tenant_id).order_by(Permission.code).all()
        result.append({"id": role.id, "name": role.name, "description": role.description, "is_system": role.is_system, "permissions": [p.code for p in perms]})
    return result


@router.post("/roles", dependencies=[Depends(require_permission("users.write"))])
def create_role(data: RoleCreateRequest, db: Session = Depends(get_db), auth=Depends(require_auth)):
    tenant_id = auth[1].tenant_id
    if db.query(Role).filter(Role.tenant_id == tenant_id, Role.name == data.name).first():
        raise HTTPException(409, "Role already exists")
    if not data.permissions:
        permissions = []
    else:
        permissions = db.query(Permission).filter(Permission.code.in_(data.permissions)).all()
        found = {p.code for p in permissions}
        missing = sorted(set(data.permissions) - found)
        if missing:
            raise HTTPException(400, f"Unknown permissions: {', '.join(missing)}")
    role = Role(tenant_id=tenant_id, name=data.name, description=data.description, is_system=False, is_active=True)
    db.add(role)
    db.flush()
    for permission in permissions:
        db.add(RolePermission(tenant_id=tenant_id, role_id=role.id, permission_id=permission.id))
    db.flush()
    return {"id": role.id, "name": role.name, "description": role.description, "permissions": [p.code for p in permissions]}
