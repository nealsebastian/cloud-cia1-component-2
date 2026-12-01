import csv
import io
import json
import logging
import os
from datetime import datetime, timezone
import functions_framework
from google.cloud import storage

logging.basicConfig(level=logging.INFO)
client = storage.Client()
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

@functions_framework.cloud_event
def process_attendance(cloud_event):
    data = cloud_event.data
    bucket_name, object_name = data["bucket"], data["name"]
    if not object_name.lower().endswith(".csv"):
        logging.warning("Skipping non-CSV object gs://%s/%s", bucket_name, object_name)
        return
    try:
        blob = client.bucket(bucket_name).blob(object_name)
        result = analyze_csv(blob.download_as_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        logging.error("Skipping invalid file %s: %s", object_name, exc)
        return
    now = datetime.now(timezone.utc)
    stem = object_name.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    output_name = f"{stem}-{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    payload = {"source_file": object_name, "processed_at": now.isoformat(), **result}
    client.bucket(OUTPUT_BUCKET).blob(output_name).upload_from_string(
        json.dumps(payload, indent=2), content_type="application/json")
    logging.info("Wrote gs://%s/%s", OUTPUT_BUCKET, output_name)
