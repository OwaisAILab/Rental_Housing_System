from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from database import init_db
from routers import houses, auth, admin, tenant
from services.apsschedular import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler()
    yield


app = FastAPI(title="Meethani Housing Society", version="0.1.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.middleware("http")
async def inject_user_context(request: Request, call_next):
    request.state.username = request.cookies.get("username", "")
    request.state.role = request.cookies.get("role", "")
    return await call_next(request)


_orig = templates.TemplateResponse
def _tr(request, name, context=None, *args, **kwargs):
    context = context or {}
    username = getattr(request.state, "username", "")
    role     = getattr(request.state, "role", "")
    context.setdefault("username",     username)
    context.setdefault("role",         role)
    context.setdefault("is_logged_in", bool(username))
    context.setdefault("is_admin",     role == "admin")
    context.setdefault("is_tenant",    role == "tenant")
    return _orig(request, name, context, *args, **kwargs)
templates.TemplateResponse = _tr


app.include_router(houses.create_router(templates), tags=["Houses"])
app.include_router(auth.create_router(templates),   tags=["Auth"])
app.include_router(admin.create_router(templates),  tags=["Admin"])
app.include_router(tenant.create_router(templates), tags=["Tenant"])
