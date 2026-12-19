from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.models import *  # noqa: F401, F403
from app.api.parties import router as parties_router
from app.api.labour import router as labour_router
from app.api.production import router as production_router
from app.api.settlements import router as settlements_router
from app.api.accounting import router as accounting_router
from app.api.expenses import router as expenses_router
from app.api.employees import router as employees_router
from app.api.sales import router as sales_router
from app.api.inventory import router as inventory_router
from app.api.payroll import router as payroll_router
from app.api.reports import router as reports_router
from app.api.auth import router as auth_router
from app.api.financial_years import router as financial_years_router
from app.api.bhatta import router as bhatta_router
from app.api.party_payments import router as party_payments_router
from app.api.saas import router as saas_router
from app.api.dashboard import router as dashboard_router
from app.api.company import router as company_router
from app.core.auth import authorize_api_request, clear_auth_context, set_auth_context
from app.core.config import settings
import jwt
import app.core.tenant  # noqa: F401
from sqlalchemy import text
from app.core.database import engine

app = FastAPI(
    title="Brick Company ERP",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def auth_context_middleware(request: Request, call_next):
    clear_auth_context()
    authorization = request.headers.get("Authorization", "")
    if authorization.lower().startswith("bearer "):
        try:
            payload = jwt.decode(authorization.split(" ", 1)[1], settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            set_auth_context(int(payload["tenant_id"]), int(payload["sub"]))
            request.state.tenant_id = int(payload["tenant_id"])
            request.state.user_id = int(payload["sub"])
        except Exception:
            clear_auth_context()
    try:
        return await call_next(request)
    finally:
        clear_auth_context()


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


app.include_router(parties_router, dependencies=[Depends(authorize_api_request)])
app.include_router(labour_router, dependencies=[Depends(authorize_api_request)])
app.include_router(production_router, dependencies=[Depends(authorize_api_request)])
app.include_router(settlements_router, dependencies=[Depends(authorize_api_request)])
app.include_router(accounting_router, dependencies=[Depends(authorize_api_request)])
app.include_router(expenses_router, dependencies=[Depends(authorize_api_request)])
app.include_router(employees_router, dependencies=[Depends(authorize_api_request)])
app.include_router(sales_router, dependencies=[Depends(authorize_api_request)])
app.include_router(inventory_router, dependencies=[Depends(authorize_api_request)])
app.include_router(payroll_router, dependencies=[Depends(authorize_api_request)])
app.include_router(reports_router, dependencies=[Depends(authorize_api_request)])
app.include_router(auth_router)
app.include_router(financial_years_router, dependencies=[Depends(authorize_api_request)])
app.include_router(bhatta_router, dependencies=[Depends(authorize_api_request)])
app.include_router(party_payments_router, dependencies=[Depends(authorize_api_request)])
app.include_router(saas_router)
app.include_router(dashboard_router)
app.include_router(company_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "brick-company-erp"}


@app.get("/health/db")
def health_db():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}


@app.get("/")
def root():
    return {
        "message": "Brick Company ERP API is running"
    }
