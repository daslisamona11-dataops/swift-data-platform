# Learning guide

## Day 1: Understand the business flow

Trace `UETR-10001` across all three sample files. UETR is the end-to-end tracking key. Then compare it with `UETR-10005`, which never reached the sample SWIFT gateway.

## Day 2: Run the local pipeline

Run the tests, then run the command in the main README. Inspect all three Gold CSV outputs and explain why each exception was classified.

## Day 3: Study Bronze to Silver

Open `glue_jobs/bronze_to_silver.py`. Focus on explicit types, validation, deduplication with `ROW_NUMBER`, and partitioned Parquet output.

## Day 4: Study reconciliation

Open `glue_jobs/silver_to_gold.py`. Explain why payments are the left side of the joins and why rule ordering matters.

## Day 5: Study orchestration and failures

Follow the Step Functions states. Describe what happens when an expected file is absent, a Glue job fails, or a quality check rejects the batch.

## Interview explanation

“I built a synthetic AWS batch data platform that reconciles internal international-payment instructions with SWIFT messages and settlement records using UETR. Raw files land in an immutable S3 Bronze layer. Glue PySpark jobs validate, standardize, and deduplicate the records into partitioned Silver Parquet datasets. The Gold job uses left joins to detect missing SWIFT messages, missing settlements, amount and currency mismatches, and SLA breaches. Step Functions coordinates the pipeline with retries and failure paths, while CloudWatch and SNS provide operational visibility.”

Do not claim production deployment until you have deployed it yourself. In interviews, distinguish between what is implemented locally, what is represented as deployable AWS code, and what you personally tested in AWS.
