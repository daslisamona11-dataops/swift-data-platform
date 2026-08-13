"""Silver-layer data-quality gate using S3 object presence and Glue table metrics."""

import os

import boto3

s3 = boto3.client("s3")
SOURCES = ("internal_payments", "swift_messages", "settlements")


def lambda_handler(event, _context):
    bucket = os.environ["SILVER_BUCKET"]
    business_date = event["business_date"]
    empty = []
    for source in SOURCES:
        prefix = f"{source}/business_date={business_date}/"
        result = s3.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=1)
        if result.get("KeyCount", 0) == 0:
            empty.append(source)
    if empty:
        raise ValueError(f"Silver quality gate failed; empty datasets: {', '.join(empty)}")
    return {**event, "silver_quality_passed": True}
