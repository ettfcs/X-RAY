from datetime import date

from fastapi import APIRouter, Depends, HTTPException

from app import db
from app.auth import current_user
from app.geo import geocode

router = APIRouter()
DAILY_QUOTES = 200


@router.post("/")
def quote(origin: str, destination: str, user: dict = Depends(current_user)):
    if db.bump_quota(user["sub"], date.today().isoformat()) > DAILY_QUOTES:
        raise HTTPException(status_code=429)
    a, b = geocode(origin[:200]), geocode(destination[:200])
    return {"price": round(4.0 + abs(a["lat"] - b["lat"]) * 1.2, 2)}
