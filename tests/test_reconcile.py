import unittest

from src.swift_reconciliation.reconcile import reconcile_payments


class ReconciliationTests(unittest.TestCase):
    def test_classifies_core_reconciliation_outcomes(self):
        payments = [
            {"payment_id": "P1", "uetr": "U1", "amount": "10.00", "currency": "USD", "created_at": "2026-01-01T10:00:00Z"},
            {"payment_id": "P2", "uetr": "U2", "amount": "20.00", "currency": "USD", "created_at": "2026-01-01T10:00:00Z"},
            {"payment_id": "P3", "uetr": "U3", "amount": "30.00", "currency": "EUR", "created_at": "2026-01-01T10:00:00Z"},
        ]
        swift = [
            {"uetr": "U1", "message_time": "2026-01-01T10:01:00Z"},
            {"uetr": "U2", "message_time": "2026-01-01T10:01:00Z"},
        ]
        settlements = [
            {"uetr": "U1", "settled_amount": "10.00", "currency": "USD", "settlement_time": "2026-01-01T10:30:00Z"},
            {"uetr": "U2", "settled_amount": "19.00", "currency": "USD", "settlement_time": "2026-01-01T10:30:00Z"},
        ]

        results = reconcile_payments(payments, swift, settlements)

        self.assertEqual([r["reconciliation_status"] for r in results], ["MATCHED", "AMOUNT_MISMATCH", "MISSING_SWIFT"])

    def test_keeps_latest_duplicate_record(self):
        payments = [
            {"payment_id": "OLD", "uetr": "U1", "amount": "10", "currency": "USD", "created_at": "2026-01-01T09:00:00Z"},
            {"payment_id": "NEW", "uetr": "U1", "amount": "10", "currency": "USD", "created_at": "2026-01-01T10:00:00Z"},
        ]
        result = reconcile_payments(payments, [], [])[0]
        self.assertEqual(result["payment_id"], "NEW")

    def test_flags_sla_breach(self):
        payments = [{"payment_id": "P1", "uetr": "U1", "amount": "10", "currency": "USD", "created_at": "2026-01-01T10:00:00Z"}]
        swift = [{"uetr": "U1", "message_time": "2026-01-01T10:01:00Z"}]
        settlements = [{"uetr": "U1", "settled_amount": "10", "currency": "USD", "settlement_time": "2026-01-01T13:00:00Z"}]
        self.assertEqual(reconcile_payments(payments, swift, settlements)[0]["sla_breached"], "true")


if __name__ == "__main__":
    unittest.main()
