import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import EMAIL_HOST, EMAIL_PORT, EMAIL_USERNAME, EMAIL_PASSWORD, EMAIL_FROM


def generate_otp() -> str:
    """Generate a 6-digit OTP code."""
    return str(random.randint(100000, 999999))


def _send_email(to_email: str, subject: str, html_body: str):
    """Core SMTP sender — raises on failure so caller can handle it."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = EMAIL_FROM
    msg["To"] = to_email
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
        server.ehlo()
        server.starttls()
        server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
        server.sendmail(EMAIL_FROM, to_email, msg.as_string())


def send_otp_email(to_email: str, full_name: str, otp: str, house_number: str):
    """Send the 6-digit verification code after application submission."""
    subject = "Verify Your Application — Meethani Housing Society Residency"
    body = f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:30px;
                border:1px solid #eee;border-radius:12px;">
        <h2 style="color:#1a1a2e;">Meethani Housing Society Residency</h2>
        <p>Hi <strong>{full_name}</strong>,</p>
        <p>Thank you for applying for <strong>House #{house_number}</strong>.</p>
        <p>Please verify your email address by entering the code below:</p>
        <div style="text-align:center;margin:30px 0;">
            <span style="font-size:42px;font-weight:700;letter-spacing:10px;
                         color:#1a1a2e;background:#f4f6f9;padding:16px 28px;
                         border-radius:10px;">{otp}</span>
        </div>
        <p style="color:#888;font-size:13px;">This code expires in 10 minutes.
        If you did not submit this application, ignore this email.</p>
    </div>
    """
    _send_email(to_email, subject, body)


def send_confirmation_email(to_email: str, full_name: str, house_number: str):
    """Send confirmation after OTP is verified — application now pending review."""
    subject = "Application Received — Meethani Housing Society Residency"
    body = f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:30px;
                border:1px solid #eee;border-radius:12px;">
        <h2 style="color:#1a1a2e;">Application Confirmed ✅</h2>
        <p>Hi <strong>{full_name}</strong>,</p>
        <p>Your application for <strong>House #{house_number}</strong> has been received
        and is now under review by our team.</p>
        <p>You will receive another email once a decision has been made.</p>
        <br>
        <p style="color:#888;font-size:13px;">Meethani Housing Society Residency Management System</p>
    </div>
    """
    _send_email(to_email, subject, body)


def send_approval_email(to_email: str, full_name: str, house_number: str, move_in_date: str):
    """Send approval notification to tenant."""
    subject = "Application Approved! — Meethani Housing Society Residency"
    body = f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:30px;
                border:1px solid #eee;border-radius:12px;">
        <h2 style="color:#06d6a0;">Congratulations! 🎉</h2>
        <p>Hi <strong>{full_name}</strong>,</p>
        <p>Your application for <strong>House #{house_number}</strong> has been
        <strong style="color:#06d6a0;">approved</strong>.</p>
        <p>Your move-in date is: <strong>{move_in_date}</strong></p>
        <p>Please log in to your tenant dashboard to view your payment schedule.</p>
        <br>
        <p style="color:#888;font-size:13px;">Meethani Housing Society Residency Management System</p>
    </div>
    """
    _send_email(to_email, subject, body)


def send_rejection_email(to_email: str, full_name: str, house_number: str):
    """Send rejection notification to tenant."""
    subject = "Application Update — Meethani Housing Society Residency"
    body = f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:30px;
                border:1px solid #eee;border-radius:12px;">
        <h2 style="color:#ef476f;">Application Update</h2>
        <p>Hi <strong>{full_name}</strong>,</p>
        <p>We regret to inform you that your application for
        <strong>House #{house_number}</strong> has not been approved at this time.</p>
        <p>You are welcome to apply for another available house.</p>
        <br>
        <p style="color:#888;font-size:13px;">Meethani Housing Society Residency Management System</p>
    </div>
    """
    _send_email(to_email, subject, body)


def send_rent_reminder_email(to_email: str, full_name: str, house_number: str,
                              amount: int, month: str):
    """Send monthly rent reminder to tenant."""
    subject = f"Rent Due for {month} — Meethani Housing Society Residency"
    body = f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:30px;
                border:1px solid #eee;border-radius:12px;">
        <h2 style="color:#1a1a2e;">Rent Reminder 🏠</h2>
        <p>Hi <strong>{full_name}</strong>,</p>
        <p>This is a reminder that your rent for <strong>{month}</strong> is due.</p>
        <div style="background:#f4f6f9;padding:16px;border-radius:8px;margin:20px 0;">
            <p style="margin:4px 0;">House: <strong>#{house_number}</strong></p>
            <p style="margin:4px 0;">Month: <strong>{month}</strong></p>
            <p style="margin:4px 0;font-size:20px;">Amount: <strong>Rs. {amount:,}</strong></p>
        </div>
        <p style="color:#888;font-size:13px;">Please contact management if you have any questions.</p>
    </div>
    """
    _send_email(to_email, subject, body)