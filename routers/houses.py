import sqlite3
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Request, HTTPException, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from database import get_db, get_house_by_id, update_house_status_db
from schemas import House, PasswordMixin
from services.email_service import generate_otp, send_otp_email, send_confirmation_email
from config import OTP_EXPIRY_MINUTES


def create_router(templates: Jinja2Templates) -> APIRouter:
    router = APIRouter()

    @router.get("/", response_class=HTMLResponse)
    async def home(request: Request):
        return templates.TemplateResponse(request, "frontpage.html", {})

    @router.get("/houses", response_model=list[House])
    async def list_houses(db: sqlite3.Connection = Depends(get_db)):
        cursor = db.cursor()
        cursor.execute("SELECT id, status FROM houses ORDER BY id")
        return [dict(row) for row in cursor.fetchall()]

    @router.get("/houses/{house_id}", response_model=House)
    async def get_house(house_id: int, db: sqlite3.Connection = Depends(get_db)):
        return get_house_by_id(db, house_id)

    # STEP 1 — Tenant submits application form
    @router.post("/apply/{house_id}")
    async def apply_for_house(
        house_id: int,
        user_id: str = Form(...),
        password: str = Form(...),
        email: str = Form(...),
        full_name: str = Form(...),
        phone_number: str = Form(...),
        cnic: str = Form(...),
        family_members: int = Form(...),
        monthly_income: int = Form(...),
        expected_move_in_date: str = Form(...),
        db: sqlite3.Connection = Depends(get_db),
    ):
        cursor = db.cursor()

        try:
            PasswordMixin(password=password)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        # Validate house is still vacant
        house = get_house_by_id(db, house_id)
        if house["status"] != "vacant":
            raise HTTPException(status_code=400, detail="This house is no longer available.")

        # Prevent duplicate active application for same CNIC
        cursor.execute(
            "SELECT id FROM applications WHERE cnic = ? AND status NOT IN ('rejected', 'unverified')",
            (cnic,)
        )
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="An active application already exists for this CNIC.")

        # Generate OTP
        otp = generate_otp()
        expires_at = (datetime.now() + timedelta(minutes=OTP_EXPIRY_MINUTES)).isoformat()
        created_at = datetime.now().isoformat()

        # Clear any old pending OTP for this email
        cursor.execute("DELETE FROM otp_pending WHERE email = ?", (email,))

        # Save everything to otp_pending — not confirmed yet
        cursor.execute("""
            INSERT INTO otp_pending
                (email, otp_code, otp_expires_at, full_name, phone, cnic,
                 user_id, password, family_members, monthly_income,
                 move_in_date, house_number, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            email, otp, expires_at, full_name, phone_number, cnic,
            user_id, password, family_members, str(monthly_income),
            expected_move_in_date, str(house_id), created_at
        ))
        db.commit()

        # Send OTP email
        try:
            send_otp_email(email, full_name, otp, str(house_id))
        except Exception as e:
            # Don't block the user if email fails — log and continue
            print(f"[Email Error] Failed to send OTP to {email}: {e}")
            raise HTTPException(status_code=500, detail=f"Could not send verification email. Please check the email address.")

        return JSONResponse({
            "message": "OTP sent",
            "email": email,
            "redirect": f"/verify-otp?email={email}"
        }, status_code=200)

    # STEP 2 — Show OTP verification page
    @router.get("/verify-otp", response_class=HTMLResponse)
    async def verify_otp_page(request: Request, email: str = ""):
        return templates.TemplateResponse(request, "verify_otp.html", {"email": email, "error": None})

    # STEP 3 — Tenant submits OTP code
    @router.post("/verify-otp", response_class=HTMLResponse)
    async def verify_otp(
        request: Request,
        email: str = Form(...),
        otp_code: str = Form(...),
        db: sqlite3.Connection = Depends(get_db),
    ):
        cursor = db.cursor()

        # Find the pending record
        cursor.execute(
            "SELECT * FROM otp_pending WHERE email = ? ORDER BY id DESC LIMIT 1", (email,)
        )
        pending = cursor.fetchone()

        if not pending:
            return templates.TemplateResponse(request, "verify_otp.html", {
                "email": email,
                "error": "No pending application found for this email. Please apply again."
            })

        pending = dict(pending)

        # Check expiry
        if datetime.now() > datetime.fromisoformat(pending["otp_expires_at"]):
            cursor.execute("DELETE FROM otp_pending WHERE email = ?", (email,))
            db.commit()
            return templates.TemplateResponse(request, "verify_otp.html", {
                "email": email,
                "error": "Your OTP has expired. Please apply again."
            })

        # Check code
        if otp_code.strip() != pending["otp_code"]:
            return templates.TemplateResponse(request, "verify_otp.html", {
                "email": email,
                "error": "Incorrect code. Please try again."
            })

        # ✅ OTP correct — register user if not exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (pending["user_id"],))
        if not cursor.fetchone():
            cursor.execute(
                "INSERT INTO users (username, password, role, email) VALUES (?, ?, 'tenant', ?)",
                (pending["user_id"], pending["password"], email)
            )

        # Save verified application as pending (visible to admin)
        cursor.execute("""
            INSERT INTO applications
                (full_name, phone, cnic, user_id, password, email,
                 family_members, monthly_income, move_in_date, house_number, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
        """, (
            pending["full_name"], pending["phone"], pending["cnic"],
            pending["user_id"], pending["password"], email,
            pending["family_members"], pending["monthly_income"],
            pending["move_in_date"], pending["house_number"]
        ))

        # Clean up pending record
        cursor.execute("DELETE FROM otp_pending WHERE email = ?", (email,))
        db.commit()

        # Send confirmation email
        try:
            send_confirmation_email(email, pending["full_name"], pending["house_number"])
        except Exception as e:
            print(f"[Email Error] Confirmation email failed: {e}")

        return templates.TemplateResponse(request, "verify_otp.html", {
            "email": email,
            "error": None,
            "success": True,
            "full_name": pending["full_name"],
            "house_number": pending["house_number"],
        })

    @router.put("/houses/{house_id}/status", response_model=House)
    async def update_house_status(
        house_id: int, status: str, db: sqlite3.Connection = Depends(get_db)
    ):
        allowed = {"vacant", "rented", "maintenance"}
        if status not in allowed:
            raise HTTPException(status_code=400, detail=f"Status must be one of: {allowed}")
        return update_house_status_db(db, house_id, status)
    return router