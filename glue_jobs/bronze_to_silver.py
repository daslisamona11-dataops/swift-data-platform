"""AWS Glue PySpark job: validate and standardize Bronze payment datasets."""

import sys

from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from pyspark.sql import Window
from pyspark.sql import functions as F
from pyspark.sql.types import DecimalType, TimestampType

ARGS = getResolvedOptions(
    sys.argv,
    ["JOB_NAME", "BRONZE_BUCKET", "SILVER_BUCKET", "BUSINESS_DATE"],
)

context = GlueContext(SparkContext.getOrCreate())
spark = context.spark_session
job = Job(context)
job.init(ARGS["JOB_NAME"], ARGS)

bronze = ARGS["BRONZE_BUCKET"]
silver = ARGS["SILVER_BUCKET"]
business_date = ARGS["BUSINESS_DATE"]


def latest(df, key, event_time):
    window = Window.partitionBy(key).orderBy(F.col(event_time).desc())
    return df.withColumn("_row_number", F.row_number().over(window)).filter("_row_number = 1").drop("_row_number")


payments = spark.read.option("header", True).csv(f"s3://{bronze}/internal_payments/business_date={business_date}/")
payments = (
    payments.withColumn("amount", F.col("amount").cast(DecimalType(18, 2)))
    .withColumn("currency", F.upper(F.trim("currency")))
    .withColumn("created_at", F.col("created_at").cast(TimestampType()))
    .withColumn("business_date", F.lit(business_date))
)
valid_payments = latest(
    payments.filter(
        F.col("uetr").isNotNull()
        & (F.length("uetr") > 0)
        & (F.col("amount") > 0)
        & F.col("currency").rlike("^[A-Z]{3}$")
        & F.col("created_at").isNotNull()
    ),
    "uetr",
    "created_at",
)

swift = spark.read.option("header", True).csv(f"s3://{bronze}/swift_messages/business_date={business_date}/")
swift = latest(
    swift.withColumn("instructed_amount", F.col("instructed_amount").cast(DecimalType(18, 2)))
    .withColumn("currency", F.upper(F.trim("currency")))
    .withColumn("message_time", F.col("message_time").cast(TimestampType()))
    .withColumn("business_date", F.lit(business_date)),
    "uetr",
    "message_time",
)

settlements = spark.read.option("header", True).csv(f"s3://{bronze}/settlements/business_date={business_date}/")
settlements = latest(
    settlements.withColumn("settled_amount", F.col("settled_amount").cast(DecimalType(18, 2)))
    .withColumn("currency", F.upper(F.trim("currency")))
    .withColumn("settlement_time", F.col("settlement_time").cast(TimestampType()))
    .withColumn("business_date", F.lit(business_date)),
    "uetr",
    "settlement_time",
)

for name, frame in (("internal_payments", valid_payments), ("swift_messages", swift), ("settlements", settlements)):
    frame.write.mode("overwrite").partitionBy("business_date").parquet(f"s3://{silver}/{name}/")

job.commit()
