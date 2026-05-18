import sqlite3
from datetime import date
from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse

from database import get_db, get_all_applications, update_application_status
from services.email_service import send_approval_email, send_rejection_email


def _require_admin(request: Request):
    if request.cookies.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required.")


def create_router(templates: Jinja2Templates) -> APIRouter:
    router = APIRouter(prefix="/admin")

    @router.get("/", response_class=HTMLResponse)
    async def admin_dashboard(request: Request, db: sqlite3.Connection = Depends(get_db)):
        _require_admin(request)
        c = db.cursor()
        c.execute("SELECT COUNT(*) FROM houses WHERE status = 'vacant'")
        vacant = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM houses WHERE status = 'rented'")
        rented = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM houses WHERE status = 'maintenance'")
        maintenance = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM applications WHERE status = 'pending'")
        pending_apps = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM users WHERE role = 'tenant'")
        total_tenants = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM payments WHERE status = 'unpaid'")
        unpaid_rents = c.fetchone()[0]

        return templates.TemplateResponse(request, "admin/dashboard.html", {
            "vacant_count": vacant,
            "rented_count": rented,
            "maintenance_count": maintenance,
            "pending_applications": pending_apps,
            "total_tenants": total_tenants,
            "unpaid_rents": unpaid_rents,
        })

    @router.get("/applications", response_class=HTMLResponse)
    async def list_applications(request: Request, db: sqlite3.Connection = Depends(get_db)):
        _require_admin(request)
        apps = get_all_applications(db)
        return templates.TemplateResponse(request, "admin/applications.html", {"applications": apps})

    @router.post("/applications/{app_id}/approve")
    async def approve_application(app_id: int, request: Request, db: sqlite3.Connection = Depends(get_db)):
        _require_admin(request)
        c = db.cursor()
        c.execute("SELECT * FROM applications WHERE id = ?", (app_id,))
        row = c.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Application not found.")
        app = dict(row)
        c.execute("UPDATE applications SET status = 'approved' WHERE id = ?", (app_id,))
        if app["house_number"]:
            c.execute("UPDATE houses SET status = 'rented' WHERE id = ?", (int(app["house_number"]),))
        current_month = date.today().strftime("%Y-%m")
        c.execute("INSERT INTO payments (user_id, house_number, amount, month, status) VALUES (?, ?, 25000, ?, 'unpaid')",
                  (app["user_id"], app["house_number"], current_month))
        db.commit()
        try:
            send_approval_email(app["email"], app["full_name"], app["house_number"], app["move_in_date"])
        except Exception as e:
            print(f"[Email Error] {e}")
        return RedirectResponse(url="/admin/applications", status_code=302)

    @router.post("/applications/{app_id}/reject")
    async def reject_application(app_id: int, request: Request, db: sqlite3.Connection = Depends(get_db)):
        _require_admin(request)
        c = db.cursor()
        c.execute("SELECT * FROM applications WHERE id = ?", (app_id,))
        row = c.fetchone()
        app = dict(row) if row else None
        update_application_status(db, app_id, "rejected")
        if app and app["house_number"]:
            c.execute("SELECT COUNT(*) FROM applications WHERE house_number = ? AND status = 'approved'", (app["house_number"],))
            if c.fetchone()[0] == 0:
                c.execute("UPDATE houses SET status = 'vacant' WHERE id = ?", (int(app["house_number"]),))
            db.commit()
        if app:
            try:
                send_rejection_email(app["email"], app["full_name"], app["house_number"])
            except Exception as e:
                print(f"[Email Error] {e}")
        return RedirectResponse(url="/admin/applications", status_code=302)

    @router.get("/houses", response_class=HTMLResponse)
    async def admin_houses(request: Request, db: sqlite3.Connection = Depends(get_db)):
        _require_admin(request)
        c = db.cursor()
        c.execute("SELECT id, status FROM houses ORDER BY id")
        houses = [dict(row) for row in c.fetchall()]
        return templates.TemplateResponse(request, "admin/houses.html", {"houses": houses})

    @router.post("/houses/{house_id}/status")
    async def update_house(house_id: int, request: Request, status: str = Form(...), db: sqlite3.Connection = Depends(get_db)):
        _require_admin(request)
        db.execute("UPDATE houses SET status = ? WHERE id = ?", (status, house_id))
        db.commit()
        return RedirectResponse(url="/admin/houses", status_code=302)

    @router.get("/payments", response_class=HTMLResponse)
    async def admin_payments(request: Request, db: sqlite3.Connection = Depends(get_db)):
        _require_admin(request)
        c = db.cursor()
        c.execute("SELECT * FROM payments ORDER BY month DESC, user_id")
        payments = [dict(row) for row in c.fetchall()]
        total_collected = sum(p["amount"] for p in payments if p["status"] == "paid")
        total_outstanding = sum(p["amount"] for p in payments if p["status"] == "unpaid")
        return templates.TemplateResponse(request, "admin/payments.html", {
            "payments": payments,
            "total_collected": total_collected,
            "total_outstanding": total_outstanding,
        })

    @router.post("/payments/{payment_id}/mark-paid")
    async def mark_payment_paid(payment_id: int, request: Request, db: sqlite3.Connection = Depends(get_db)):
        _require_admin(request)
        db.execute("UPDATE payments SET status = 'paid', paid_on = ? WHERE id = ?",
                   (date.today().isoformat(), payment_id))
        db.commit()
        return RedirectResponse(url="/admin/payments", status_code=302)

    return router
