import os
from functools import lru_cache

import httpx

GEOCODE_URL = "https://api.paid-geocoder.example/v1/geocode"


@lru_cache(maxsize=10_000)
def geocode(address: str) -> dict:
    """Paid per request."""
    response = httpx.get(GEOCODE_URL, params={"q": address, "key": os.environ["GEOCODER_KEY"]}, timeout=5)
    response.raise_for_status()
    return response.json()
