import sqlite3
from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse

from database import get_db


def create_router(templates: Jinja2Templates) -> APIRouter:
    router = APIRouter(prefix="/tenant")

    @router.get("/dashboard", response_class=HTMLResponse)
    async def tenant_dashboard(request: Request, db: sqlite3.Connection = Depends(get_db)):
        username = request.cookies.get("username")
        if not username:
            return RedirectResponse(url="/login", status_code=302)

        c = db.cursor()

        c.execute("""
            SELECT * FROM applications
            WHERE user_id = ? AND status = 'approved'
            ORDER BY id DESC LIMIT 1
        """, (username,))
        application = c.fetchone()
        application = dict(application) if application else None

        pending_application = None
        if not application:
            c.execute("""
                SELECT * FROM applications
                WHERE user_id = ? AND status = 'pending'
                ORDER BY id DESC LIMIT 1
            """, (username,))
            row = c.fetchone()
            pending_application = dict(row) if row else None

        payments = []
        outstanding_count = 0
        if application:
            c.execute("SELECT * FROM payments WHERE user_id = ? ORDER BY month DESC", (username,))
            payments = [dict(r) for r in c.fetchall()]
            outstanding_count = sum(1 for p in payments if p["status"] == "unpaid")

        return templates.TemplateResponse(request, "tenant/dashboard.html", {
            "application": application,
            "pending_application": pending_application,
            "payments": payments,
            "outstanding_count": outstanding_count,
        })

    return router
