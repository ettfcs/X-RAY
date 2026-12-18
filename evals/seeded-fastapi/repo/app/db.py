INVOICES: dict[int, dict] = {}
QUOTE_COUNTS: dict[tuple[str, str], int] = {}
PENDING_ADDRESSES: list[str] = []


def get_invoice(invoice_id: int) -> dict | None:
    return INVOICES.get(invoice_id)


def invoices_of(user_id: str) -> list[dict]:
    return [i for i in INVOICES.values() if i["owner_id"] == user_id]


def bump_quota(user_id: str, day: str) -> int:
    QUOTE_COUNTS[(user_id, day)] = QUOTE_COUNTS.get((user_id, day), 0) + 1
    return QUOTE_COUNTS[(user_id, day)]
