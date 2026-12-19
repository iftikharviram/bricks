from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import timedelta
from contextvars import ContextVar

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.time import utcnow
from app.models.tenant import Membership, Permission, RefreshToken, Role, RolePermission, Tenant
from app.models.user import User

bearer = HTTPBearer(auto_error=False)
_current_tenant_id: ContextVar[int | None] = ContextVar("current_tenant_id", default=None)
_current_user_id: ContextVar[int | None] = ContextVar("current_user_id", default=None)


def set_auth_context(tenant_id: int | None, user_id: int | None) -> None:
    _current_tenant_id.set(tenant_id)
    _current_user_id.set(user_id)


def clear_auth_context() -> None:
    _current_tenant_id.set(None)
    _current_user_id.set(None)


def current_tenant_id() -> int | None:
    return _current_tenant_id.get()


def current_user_id() -> int | None:
    return _current_user_id.get()


def hash_password(value: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(value.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=64)
    return "scrypt$16384$8$1$" + base64.urlsafe_b64encode(salt).decode() + "$" + base64.urlsafe_b64encode(digest).decode()


def verify_password(value: str, hashed: str) -> bool:
    try:
        algorithm, n, r, p, salt_b64, digest_b64 = hashed.split("$", 5)
        if algorithm != "scrypt":
            return False
        salt = base64.urlsafe_b64decode(salt_b64.encode())
        expected = base64.urlsafe_b64decode(digest_b64.encode())
        actual = hashlib.scrypt(value.encode("utf-8"), salt=salt, n=int(n), r=int(r), p=int(p), dklen=len(expected))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _encode(payload: dict, expires: timedelta) -> str:
    data = dict(payload)
    # PyJWT treats naive datetimes as UTC. datetime.now() is LOCAL time, which
    # put iat/exp hours in the future on non-UTC machines and made every token
    # fail verification with ImmatureSignatureError ("token is not yet valid").
    data["exp"] = utcnow() + expires
    data["iat"] = utcnow()
    return jwt.encode(data, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: int, tenant_id: int, role_id: int) -> str:
    return _encode({"sub": str(user_id), "tenant_id": tenant_id, "role_id": role_id, "type": "access"}, timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))


def create_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def authenticate_token(token: str, db: Session) -> tuple[User, Membership]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise ValueError("Invalid token type")
        user_id = int(payload["sub"])
        tenant_id = int(payload["tenant_id"])
    except (jwt.PyJWTError, KeyError, ValueError, TypeError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user = db.get(User, user_id)
    membership = db.query(Membership).filter(
        Membership.user_id == user_id,
        Membership.tenant_id == tenant_id,
        Membership.is_active.is_(True),
    ).first()
    tenant = db.get(Tenant, tenant_id)
    if not user or not user.is_active or not membership or not tenant or not tenant.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account or tenant is inactive")

    set_auth_context(tenant_id, user_id)
    return user, membership


def require_auth(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> tuple[User, Membership]:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    auth = authenticate_token(credentials.credentials, db)
    request.state.tenant_id = auth[1].tenant_id
    request.state.user_id = auth[0].id
    return auth


def require_permission(code: str):
    def dependency(auth=Depends(require_auth), db: Session = Depends(get_db)):
        user, membership = auth
        role = db.get(Role, membership.role_id)
        if not role or not role.is_active:
            raise HTTPException(status_code=403, detail="Role is inactive")
        allowed = db.query(RolePermission).join(Permission).filter(
            RolePermission.role_id == role.id,
            Permission.code == code,
        ).first()
        if not allowed:
            raise HTTPException(status_code=403, detail=f"Permission required: {code}")
        return user
    return dependency


def require_any_permission(*codes: str):
    def dependency(auth=Depends(require_auth), db: Session = Depends(get_db)):
        user, membership = auth
        count = db.query(RolePermission).join(Permission).filter(
            RolePermission.role_id == membership.role_id,
            Permission.code.in_(codes),
        ).count()
        if count == 0:
            raise HTTPException(status_code=403, detail="Required permission is missing")
        return user
    return dependency


PATH_PERMISSIONS = {
    "/api/parties": ("parties.read", "parties.write"),
    "/api/labour": ("labour.read", "labour.write"),
    "/api/production": ("production.read", "production.write"),
    "/api/settlements": ("labour.read", "labour.write"),
    "/api/accounting": ("accounting.read", "accounting.write"),
    "/api/expenses": ("expenses.read", "expenses.write"),
    "/api/employees": ("employees.read", "employees.write"),
    "/api/sales": ("sales.read", "sales.write"),
    "/api/inventory": ("inventory.read", "inventory.write"),
    "/api/payroll": ("payroll.read", "payroll.write"),
    "/api/reports": ("reports.read", "reports.read"),
    "/api/financial-years": ("accounting.read", "accounting.write"),
    "/api/bhatta": ("production.read", "production.write"),
    "/api/party-payments": ("payments.read", "payments.write"),
}


def authorize_api_request(request: Request, auth=Depends(require_auth), db: Session = Depends(get_db)):
    set_auth_context(auth[1].tenant_id, auth[0].id)
    method = request.method.upper()
    required = None
    for prefix, permissions in PATH_PERMISSIONS.items():
        if request.url.path == prefix or request.url.path.startswith(prefix + "/"):
            required = permissions[0] if method in {"GET", "HEAD", "OPTIONS"} else permissions[1]
            break
    if required is None:
        return auth[0]
    allowed = db.query(RolePermission).join(Permission).filter(
        RolePermission.role_id == auth[1].role_id,
        Permission.code == required,
    ).first()
    if not allowed:
        raise HTTPException(status_code=403, detail=f"Permission required: {required}")
    return auth[0]
