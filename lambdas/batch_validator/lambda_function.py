"""Validate that each expected Bronze prefix contains at least one object."""

import os

import boto3

s3 = boto3.client("s3")
EXPECTED_SOURCES = ("internal_payments", "swift_messages", "settlements")


def lambda_handler(event, _context):
    bucket = os.environ["BRONZE_BUCKET"]
    business_date = event["business_date"]
    missing = []
    counts = {}
    for source in EXPECTED_SOURCES:
        prefix = f"{source}/business_date={business_date}/"
        response = s3.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=1000)
        count = response.get("KeyCount", 0)
        counts[source] = count
        if count == 0:
            missing.append(source)
    if missing:
        raise ValueError(f"Incomplete batch for {business_date}; missing sources: {', '.join(missing)}")
    return {"business_date": business_date, "source_object_counts": counts, "batch_ready": True}
