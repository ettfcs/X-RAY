#!/usr/bin/env python3
"""Nightly per-shop totals export.

Runs from cron on the export VM (see jobs/crontab). Reads yesterday's
appointments through the Supabase REST API, adds them up per shop and uploads
one CSV file to the exports bucket. A full run takes about two minutes.
"""
import csv
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request
from collections import defaultdict

SUPABASE_URL = os.environ["SUPABASE_URL"]
SERVICE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
BUCKET = os.environ.get("EXPORT_BUCKET", "randevu-exports")
OUT_DIR = os.environ.get("EXPORT_DIR", "/var/lib/randevu/exports")
PAGE_SIZE = 1000


def fetch_day(day):
    """All appointments that start on `day` (Istanbul time), read page by page."""
    next_day = day + dt.timedelta(days=1)
    rows = []
    while True:
        query = urllib.parse.urlencode([
            ("select", "shop_id,price,status"),
            ("starts_at", f"gte.{day}T00:00:00+03:00"),
            ("starts_at", f"lt.{next_day}T00:00:00+03:00"),
            ("order", "id"),
            ("limit", PAGE_SIZE),
            ("offset", len(rows)),
        ])
        request = urllib.request.Request(
            f"{SUPABASE_URL}/rest/v1/appointments?{query}",
            headers={"apikey": SERVICE_KEY, "Authorization": f"Bearer {SERVICE_KEY}"},
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            page = json.load(response)
        rows.extend(page)
        if len(page) < PAGE_SIZE:
            return rows


def totals_per_shop(rows):
    totals = defaultdict(lambda: {"booked": 0, "done": 0, "cancelled": 0, "revenue": 0.0})
    for row in rows:
        shop = totals[row["shop_id"]]
        shop[row["status"]] += 1
        if row["status"] == "done":
            shop["revenue"] += float(row["price"] or 0)
    return totals


def write_csv(day, totals):
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, f"shops-{day}.csv")
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["day", "shop_id", "booked", "done", "cancelled", "revenue"])
        for shop_id, t in sorted(totals.items()):
            writer.writerow([day, shop_id, t["booked"], t["done"], t["cancelled"], f"{t['revenue']:.2f}"])
    return path


def main():
    day = dt.date.today() - dt.timedelta(days=1)
    rows = fetch_day(day)
    path = write_csv(day, totals_per_shop(rows))
    subprocess.run(["gsutil", "cp", path, f"gs://{BUCKET}/daily/"], check=True)
    print(f"{day}: {len(rows)} appointments exported to {path}")


if __name__ == "__main__":
    sys.exit(main())
