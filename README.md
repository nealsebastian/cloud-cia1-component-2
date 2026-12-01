# Event-Driven Serverless Processing on AWS and Google Cloud

A cross-cloud attendance CSV pipeline for the Cloud Computing CIA assignment. An object-created event on a storage input bucket invokes a serverless function. The function validates the CSV, computes student count and average attendance, identifies students below 75%, and writes a timestamped JSON report to a separate output bucket.

## Repository layout
- `terraform/`: four private storage buckets (AWS S3 and Google Cloud Storage)
- `aws/`: AWS Lambda handler
- `gcp/`: Google Cloud Run function handler
- `sample-data/`: valid CSV, missing-column CSV, and non-CSV test input

## Input schema
`student_id,name,classes_held,classes_attended`

Attendance percentage = `classes_attended / classes_held * 100`. The output includes the number of students, arithmetic mean of individual attendance percentages, and students below 75%. Invalid values and empty CSVs are rejected and logged.

## Provision storage with Terraform
Requirements: Terraform 1.5+, AWS credentials with S3 bucket permissions, and Google Cloud credentials with Storage bucket permissions.

```powershell
cd terraform
terraform init
terraform plan -var="gcp_project_id=YOUR_GCP_PROJECT_ID"
terraform apply -var="gcp_project_id=YOUR_GCP_PROJECT_ID"
```

Defaults: AWS `ap-south-1`, GCP `asia-south1`. Bucket names receive a random suffix. Input buckets have a seven-day object lifecycle; output buckets have versioning enabled. All buckets are private.

Cleanup:
```powershell
terraform destroy -var="gcp_project_id=YOUR_GCP_PROJECT_ID"
```
Empty buckets before destroy. `force_destroy` defaults to false; only enable it if you intentionally want Terraform to delete bucket contents.

## AWS deployment
Deploy `aws/lambda_function.py` as a Python Lambda function. Set `OUTPUT_BUCKET` to the Terraform output bucket name. Give the Lambda execution role least-privilege access to read objects from the input bucket, write objects to the output bucket, and write CloudWatch logs. Configure an S3 ObjectCreated notification on the input bucket only.

## Google Cloud deployment
Deploy `gcp/main.py` as a 2nd-gen Cloud Run function with entry point `process_attendance`. Install `gcp/requirements.txt` and set `OUTPUT_BUCKET`. Give its dedicated service account object-read access on the input bucket and object-create access on the output bucket. Configure an Eventarc Cloud Storage object-finalized trigger on the input bucket. The Cloud Storage service agent may need Pub/Sub Publisher for Eventarc delivery.

## Test plan
Upload each sample file to each input bucket:
- `attendance.csv`: should produce a JSON report.
- `missing-columns.csv`: should log a validation error and skip.
- `invalid-file.txt`: should log a non-CSV warning and skip.

Inspect AWS CloudWatch Logs and Google Cloud Logging. Record cold and warm invocation times from actual executions; do not invent measurements.

## Recursion prevention
Only input buckets should have event notifications/triggers. Output JSON files must be written to output buckets that are not connected to the processing trigger.

## Security and cost
Never commit access keys, service-account keys, Terraform state, or local environment files. Use least-privilege IAM, private buckets, budget alerts, and eligible free-tier/credit resources. Verify current pricing and free-tier eligibility in each cloud console.

## Scope and evidence
Terraform here provisions the four storage buckets. Function deployment, IAM bindings, event triggers, log inspection, and performance measurements are separate validation steps. Add screenshots and measured results to the report only after completing those steps in the cloud consoles.
