from fastapi import APIRouter, Depends, HTTPException

from app import db
from app.auth import current_user

router = APIRouter()


@router.get("/")
def list_invoices(user: dict = Depends(current_user)):
    return db.invoices_of(user["sub"])


@router.get("/{invoice_id}")
def get_invoice(invoice_id: int):
    invoice = db.get_invoice(invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404)
    return invoice
