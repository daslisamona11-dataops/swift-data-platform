"""AWS Glue PySpark job: reconcile Silver datasets and create Gold outputs."""

import sys

from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from pyspark.sql import functions as F

ARGS = getResolvedOptions(sys.argv, ["JOB_NAME", "SILVER_BUCKET", "GOLD_BUCKET", "BUSINESS_DATE", "SLA_MINUTES"])
context = GlueContext(SparkContext.getOrCreate())
spark = context.spark_session
job = Job(context)
job.init(ARGS["JOB_NAME"], ARGS)

silver, gold = ARGS["SILVER_BUCKET"], ARGS["GOLD_BUCKET"]
date, sla = ARGS["BUSINESS_DATE"], int(ARGS["SLA_MINUTES"])
payments = spark.read.parquet(f"s3://{silver}/internal_payments/business_date={date}/").alias("p")
swift = spark.read.parquet(f"s3://{silver}/swift_messages/business_date={date}/").alias("w")
settlements = spark.read.parquet(f"s3://{silver}/settlements/business_date={date}/").alias("s")

detail = payments.join(swift, "uetr", "left").join(settlements, "uetr", "left")
detail = detail.withColumn(
    "reconciliation_status",
    F.when(F.col("w.uetr").isNull(), "MISSING_SWIFT")
    .when(F.col("s.uetr").isNull(), "MISSING_SETTLEMENT")
    .when(F.col("p.currency") != F.col("s.currency"), "CURRENCY_MISMATCH")
    .when(F.col("p.amount") != F.col("s.settled_amount"), "AMOUNT_MISMATCH")
    .otherwise("MATCHED"),
).withColumn(
    "settlement_minutes",
    ((F.col("settlement_time").cast("long") - F.col("created_at").cast("long")) / 60).cast("long"),
).withColumn("sla_breached", F.col("settlement_minutes") > F.lit(sla))

detail.write.mode("overwrite").parquet(f"s3://{gold}/reconciliation_detail/business_date={date}/")
detail.filter(F.col("reconciliation_status") != "MATCHED").write.mode("overwrite").parquet(
    f"s3://{gold}/exceptions/business_date={date}/"
)

summary = detail.groupBy("reconciliation_status").agg(F.count("*").alias("payment_count"), F.sum("amount").alias("total_amount"))
summary.write.mode("overwrite").parquet(f"s3://{gold}/daily_summary/business_date={date}/")
job.commit()
