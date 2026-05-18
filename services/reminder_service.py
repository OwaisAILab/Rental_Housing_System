import sqlite3
from datetime import date, datetime
from database import DB
from services.email_service import send_rent_reminder_email


def check_overdue_rents():
    """
    Runs every day at 8 AM via APScheduler.
    Sends reminder emails to all tenants with overdue unpaid rent.
    """
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    today = date.today()

    cursor.execute("""
        SELECT
            p.id,
            p.user_id,
            p.house_number,
            p.amount,
            p.month,
            p.status,
            a.full_name,
            a.email
        FROM payments p
        JOIN applications a
            ON p.user_id = a.user_id AND a.status = 'approved'
        WHERE p.status = 'unpaid'
    """)

    unpaid_rents = cursor.fetchall()
    conn.close()

    if not unpaid_rents:
        print("[Reminder] No unpaid rents.")
        return

    for row in unpaid_rents:
        payment = dict(row)
        try:
            rent_month = datetime.strptime(payment["month"], "%Y-%m")
            due_date = date(rent_month.year, rent_month.month, 1)

            if today > due_date:
                formatted_month = rent_month.strftime("%B %Y")
                send_rent_reminder_email(
                    to_email=payment["email"],
                    full_name=payment["full_name"],
                    house_number=payment["house_number"],
                    amount=payment["amount"],
                    month=formatted_month
                )
                print(f"[Reminder Sent] {payment['full_name']} — House #{payment['house_number']} — {formatted_month}")

        except Exception as e:
            print(f"[Reminder Failed] {payment['user_id']}: {e}")
