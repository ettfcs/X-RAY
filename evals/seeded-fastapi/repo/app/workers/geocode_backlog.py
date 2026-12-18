"""Run by the scheduler every five minutes: `python -m app.workers.geocode_backlog`."""

from app import db
from app.geo import geocode


def run() -> None:
    for address in list(db.PENDING_ADDRESSES):
        while True:
            try:
                geocode.__wrapped__(address)
                db.PENDING_ADDRESSES.remove(address)
                break
            except Exception:
                continue


if __name__ == "__main__":
    run()
