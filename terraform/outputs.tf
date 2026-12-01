output "aws_input_bucket" { value = aws_s3_bucket.input.bucket }
output "aws_output_bucket" { value = aws_s3_bucket.output.bucket }
output "gcp_input_bucket" { value = google_storage_bucket.input.name }
output "gcp_output_bucket" { value = google_storage_bucket.output.name }
