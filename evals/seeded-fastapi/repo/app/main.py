from fastapi import Depends, FastAPI

from app.auth import current_user
from app.routers import account, invoices, quotes, uploads, webhooks

app = FastAPI(title="Parcel Quotes")
app.include_router(account.router, prefix="/account")
app.include_router(uploads.router, prefix="/uploads")
app.include_router(webhooks.router, prefix="/webhooks")
app.include_router(invoices.router, prefix="/invoices", dependencies=[Depends(current_user)])
app.include_router(quotes.router, prefix="/quotes", dependencies=[Depends(current_user)])
