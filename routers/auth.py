import sqlite3
from fastapi import APIRouter, Depends, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from database import get_db, get_user_by_username


def create_router(templates: Jinja2Templates) -> APIRouter:
    router = APIRouter()

    @router.get("/login", response_class=HTMLResponse)
    async def login_page(request: Request):
        return templates.TemplateResponse(request, "login.html", {"error": None})

    @router.post("/login", response_class=HTMLResponse)
    async def login(
        request: Request,
        username: str = Form(...),
        password: str = Form(..., min_length=8, max_length=16),
        db: sqlite3.Connection = Depends(get_db),
    ):
        user = get_user_by_username(db, username)
        if not user or user["password"] != password:
            return templates.TemplateResponse(request, "login.html", {"error": "Invalid username or password."})

        redirect_url = "/admin/" if user["role"] == "admin" else "/tenant/dashboard"
        response = RedirectResponse(url=redirect_url, status_code=302)
        response.set_cookie(key="username", value=user["username"], httponly=True)
        response.set_cookie(key="role", value=user["role"], httponly=True)
        return response

    @router.get("/logout")
    async def logout():
        response = RedirectResponse(url="/", status_code=302)
        response.delete_cookie("username")
        response.delete_cookie("role")
        return response

    return router
