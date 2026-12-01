import csv
import io
import json
import logging
import os
from datetime import datetime, timezone
from urllib.parse import unquote_plus
import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)
s3 = boto3.client("s3")
OUTPUT_BUCKET = os.environ["OUTPUT_BUCKET"]
REQUIRED = {"student_id", "name", "classes_held", "classes_attended"}

def analyze_csv(text):
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or not REQUIRED.issubset(set(reader.fieldnames)):
        raise ValueError("CSV is missing required columns")
    rates, below, count = [], [], 0
    for line, row in enumerate(reader, start=2):
        try:
            held, attended = int(row["classes_held"]), int(row["classes_attended"])
            if held <= 0 or attended < 0 or attended > held:
                raise ValueError("attendance values out of range")
        except (TypeError, ValueError, KeyError) as exc:
            raise ValueError(f"Invalid CSV line {line}: {exc}") from exc
        rate = attended / held * 100
        rates.append(rate)
        count += 1
        if rate < 75:
            below.append({"student_id": row["student_id"], "name": row["name"],
                          "attendance_percentage": round(rate, 2)})
    if not count:
        raise ValueError("CSV contains no student records")
    return {"student_count": count,
            "average_attendance_percentage": round(sum(rates) / count, 2),
            "students_below_75_percent": below}

def lambda_handler(event, context):
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = unquote_plus(record["s3"]["object"]["key"])
        if not key.lower().endswith(".csv"):
            logger.warning("Skipping non-CSV object s3://%s/%s", bucket, key)
            continue
        try:
            body = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
            result = analyze_csv(body.decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError) as exc:
            logger.error("Skipping invalid file %s: %s", key, exc)
            continue
        except Exception:
            logger.exception("Failed processing s3://%s/%s", bucket, key)
            raise
        now = datetime.now(timezone.utc)
        stem = key.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        output_key = f"{stem}-{now.strftime('%Y%m%dT%H%M%SZ')}.json"
        payload = {"source_file": key, "processed_at": now.isoformat(), **result}
        s3.put_object(Bucket=OUTPUT_BUCKET, Key=output_key,
                      Body=json.dumps(payload, indent=2).encode("utf-8"),
                      ContentType="application/json")
        logger.info("Wrote s3://%s/%s", OUTPUT_BUCKET, output_key)
    return {"statusCode": 200, "body": "Processing complete"}
