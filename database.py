import sqlite3
from fastapi import HTTPException

DB = "residency.db"


def get_db():
    conn = sqlite3.connect(DB, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS houses (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            status TEXT    NOT NULL DEFAULT 'vacant'
        )
    """)
    c.execute("SELECT COUNT(*) FROM houses")
    if c.fetchone()[0] == 0:
        c.executemany("INSERT INTO houses (status) VALUES (?)", [("vacant",)] * 100)

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT    UNIQUE NOT NULL,
            password TEXT    NOT NULL,
            role     TEXT    NOT NULL DEFAULT 'tenant',
            email    TEXT
        )
    """)
    c.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO users (username, password, role) VALUES ('admin', 'password', 'admin')")

    c.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name      TEXT    NOT NULL,
            phone          TEXT    NOT NULL,
            cnic           TEXT    NOT NULL,
            user_id        TEXT    NOT NULL,
            password       TEXT    NOT NULL,
            email          TEXT    NOT NULL,
            family_members INTEGER NOT NULL,
            monthly_income TEXT    NOT NULL,
            move_in_date   TEXT    NOT NULL,
            house_number   TEXT,
            status         TEXT    NOT NULL DEFAULT 'unverified'
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS otp_pending (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            email          TEXT    NOT NULL,
            otp_code       TEXT    NOT NULL,
            otp_expires_at TEXT    NOT NULL,
            full_name      TEXT    NOT NULL,
            phone          TEXT    NOT NULL,
            cnic           TEXT    NOT NULL,
            user_id        TEXT    NOT NULL,
            password       TEXT    NOT NULL,
            family_members INTEGER NOT NULL,
            monthly_income TEXT    NOT NULL,
            move_in_date   TEXT    NOT NULL,
            house_number   TEXT    NOT NULL,
            created_at     TEXT    NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      TEXT    NOT NULL,
            house_number TEXT    NOT NULL,
            amount       INTEGER NOT NULL,
            month        TEXT    NOT NULL,
            status       TEXT    NOT NULL DEFAULT 'unpaid',
            paid_on      TEXT,
            FOREIGN KEY (user_id) REFERENCES users(username)
        )
    """)

    conn.commit()
    conn.close()


def get_house_by_id(db: sqlite3.Connection, house_id: int):
    row = db.execute("SELECT id, status FROM houses WHERE id = ?", (house_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="House not found")
    return dict(row)


def update_house_status_db(db: sqlite3.Connection, house_id: int, new_status: str):
    db.execute("UPDATE houses SET status = ? WHERE id = ?", (new_status, house_id))
    db.commit()
    return get_house_by_id(db, house_id)


def get_user_by_username(db: sqlite3.Connection, username: str):
    row = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    return dict(row) if row else None


def get_all_applications(db: sqlite3.Connection):
    rows = db.execute(
        "SELECT * FROM applications WHERE status != 'unverified' ORDER BY id DESC"
    ).fetchall()
    return [dict(r) for r in rows]


def get_application_by_id(db: sqlite3.Connection, app_id: int):
    row = db.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Application not found")
    return dict(row)


def update_application_status(db: sqlite3.Connection, app_id: int, new_status: str):
    db.execute("UPDATE applications SET status = ? WHERE id = ?", (new_status, app_id))
    db.commit()
    return get_application_by_id(db, app_id)
