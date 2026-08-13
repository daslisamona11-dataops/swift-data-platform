# SWIFT Payment Reconciliation Data Platform

An original, synthetic learning project that demonstrates a daily AWS batch pipeline for reconciling international payment records across an internal payment system, a SWIFT gateway, and a settlement system.

No real customer, payment, or bank-confidential data is included.

## Business problem

Operations teams need to verify that payments initiated internally were transmitted through SWIFT and settled successfully. The pipeline identifies missing SWIFT messages, missing settlements, amount or currency mismatches, duplicates, invalid records, and SLA breaches.

## Architecture

```text
Source files -> S3 Bronze -> Glue PySpark -> S3 Silver -> DQ gate
                                                    -> Glue aggregation -> S3 Gold
EventBridge -> Step Functions                                      -> Athena/QuickSight
CloudWatch + SNS monitor and alert across the workflow
```

## Medallion layers

- **Bronze:** immutable CSV/JSON source records plus ingestion metadata.
- **Silver:** typed, validated, deduplicated, standardized Parquet datasets.
- **Gold:** reconciliation details, daily control totals, exception queues, and SLA metrics.

## Repository structure

```text
data/sample/                 Synthetic input data
src/swift_reconciliation/    Testable reconciliation logic
glue_jobs/                   AWS Glue PySpark entry points
lambdas/batch_validator/     Lightweight batch-arrival validation
step_functions/              Workflow definition
infrastructure/              IAM policy templates
tests/                       Unit tests
docs/                        Architecture and learning guide
```

## Run locally

Python 3.10+ is sufficient for the local learning path.

```bash
python -m unittest discover -s tests -v
python -m src.swift_reconciliation.pipeline \
  --payments data/sample/internal_payments.csv \
  --swift data/sample/swift_messages.csv \
  --settlements data/sample/settlements.csv \
  --output build/gold
```

The output contains `reconciliation_detail.csv`, `exceptions.csv`, and `daily_summary.csv`.

## Reconciliation rules

1. Validate UETR, amount, currency, status, and timestamps.
2. Keep the latest source record per business key.
3. Left-join internal payments to SWIFT and settlement records using UETR.
4. Classify each payment as `MATCHED`, `MISSING_SWIFT`, `MISSING_SETTLEMENT`, `AMOUNT_MISMATCH`, or `CURRENCY_MISMATCH`.
5. Calculate settlement duration and flag payments exceeding the configured SLA.
6. Produce batch control totals and stop Gold processing when critical quality checks fail.

## Production notes

The repository uses synthetic CSV files for local learning. In AWS, raw records land in S3, Glue writes partitioned Parquet, Step Functions coordinates jobs with retries, and SNS reports failures. Resource names and ARNs in templates must be replaced for your AWS account.

## Attribution

The high-level AWS medallion pattern was inspired by public learning material, including Darshil Parmar's YouTube data-pipeline demonstration. All payment schemas, reconciliation rules, sample data, code, and documentation in this repository are original for this learning project.
