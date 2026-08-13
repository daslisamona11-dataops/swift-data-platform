"""Command-line runner for the local reconciliation learning path."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

from .reconcile import reconcile_payments


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write(path: Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(payments: Path, swift: Path, settlements: Path, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    results = reconcile_payments(_read(payments), _read(swift), _read(settlements))
    fields = list(results[0]) if results else ["uetr"]
    _write(output / "reconciliation_detail.csv", results, fields)
    _write(output / "exceptions.csv", [r for r in results if r["reconciliation_status"] != "MATCHED"], fields)

    counts = Counter(row["reconciliation_status"] for row in results)
    summary = [{"metric": "total_payments", "value": str(len(results))}]
    summary.extend({"metric": key.lower(), "value": str(value)} for key, value in sorted(counts.items()))
    summary.append({"metric": "sla_breaches", "value": str(sum(r["sla_breached"] == "true" for r in results))})
    _write(output / "daily_summary.csv", summary, ["metric", "value"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Reconcile synthetic SWIFT payment records")
    parser.add_argument("--payments", type=Path, required=True)
    parser.add_argument("--swift", type=Path, required=True)
    parser.add_argument("--settlements", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.payments, args.swift, args.settlements, args.output)


if __name__ == "__main__":
    main()
