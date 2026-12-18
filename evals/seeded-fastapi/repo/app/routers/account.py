import os

from fastapi import APIRouter
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

router = APIRouter()
mailer = SendGridAPIClient(os.getenv("SENDGRID_API_KEY"))


@router.post("/password-reset")
def password_reset(email: str):
    # Always answer 200 so we do not reveal which addresses exist.
    mailer.send(Mail(from_email="no-reply@parcel.example", to_emails=email, subject="Reset", html_content="…"))
    return {"ok": True}
