"""Pure-Python reconciliation logic used for local learning and unit tests."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Iterable

VALID_CURRENCIES = {"USD", "EUR", "GBP", "INR", "CAD"}


def _amount(value: str) -> Decimal:
    try:
        result = Decimal(value)
    except (InvalidOperation, TypeError) as exc:
        raise ValueError(f"Invalid amount: {value}") from exc
    if result <= 0:
        raise ValueError(f"Amount must be positive: {value}")
    return result


def _timestamp(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"Invalid timestamp: {value}") from exc
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _latest(rows: Iterable[dict[str, str]], key: str, timestamp: str) -> dict[str, dict[str, str]]:
    latest: dict[str, dict[str, str]] = {}
    for row in rows:
        business_key = row.get(key, "").strip()
        if not business_key:
            raise ValueError(f"Missing required key: {key}")
        if business_key not in latest or _timestamp(row[timestamp]) > _timestamp(latest[business_key][timestamp]):
            latest[business_key] = row
    return latest


def reconcile_payments(
    payments: Iterable[dict[str, str]],
    swift_messages: Iterable[dict[str, str]],
    settlements: Iterable[dict[str, str]],
    sla_minutes: int = 120,
) -> list[dict[str, str]]:
    """Return one reconciliation result per latest internal payment UETR."""
    payment_by_uetr = _latest(payments, "uetr", "created_at")
    swift_by_uetr = _latest(swift_messages, "uetr", "message_time")
    settlement_by_uetr = _latest(settlements, "uetr", "settlement_time")
    results: list[dict[str, str]] = []

    for uetr, payment in sorted(payment_by_uetr.items()):
        payment_amount = _amount(payment["amount"])
        payment_currency = payment["currency"].upper()
        if payment_currency not in VALID_CURRENCIES:
            raise ValueError(f"Unsupported currency for {uetr}: {payment_currency}")

        swift = swift_by_uetr.get(uetr)
        settlement = settlement_by_uetr.get(uetr)
        status = "MATCHED"

        if swift is None:
            status = "MISSING_SWIFT"
        elif settlement is None:
            status = "MISSING_SETTLEMENT"
        elif payment_currency != settlement["currency"].upper():
            status = "CURRENCY_MISMATCH"
        elif payment_amount != _amount(settlement["settled_amount"]):
            status = "AMOUNT_MISMATCH"

        settlement_minutes = ""
        sla_breached = "false"
        if settlement:
            elapsed = _timestamp(settlement["settlement_time"]) - _timestamp(payment["created_at"])
            minutes = int(elapsed.total_seconds() // 60)
            settlement_minutes = str(minutes)
            sla_breached = str(minutes > sla_minutes).lower()

        results.append(
            {
                "uetr": uetr,
                "payment_id": payment["payment_id"],
                "amount": str(payment_amount),
                "currency": payment_currency,
                "reconciliation_status": status,
                "settlement_minutes": settlement_minutes,
                "sla_breached": sla_breached,
            }
        )
    return results
