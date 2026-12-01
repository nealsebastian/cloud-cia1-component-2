terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
    google = { source = "hashicorp/google", version = "~> 6.0" }
    random = { source = "hashicorp/random", version = "~> 3.6" }
  }
}
provider "aws" { region = var.aws_region }
provider "google" {
  project = var.gcp_project_id
  region  = var.gcp_region
}
resource "random_id" "suffix" { byte_length = 4 }
locals { suffix = random_id.suffix.hex }

resource "aws_s3_bucket" "input" {
  bucket = "${var.project_prefix}-aws-input-${local.suffix}"
  force_destroy = var.force_destroy
  tags = { Project = var.project_prefix, Purpose = "input" }
}
resource "aws_s3_bucket" "output" {
  bucket = "${var.project_prefix}-aws-output-${local.suffix}"
  force_destroy = var.force_destroy
  tags = { Project = var.project_prefix, Purpose = "output" }
}
resource "aws_s3_bucket_public_access_block" "input" {
  bucket = aws_s3_bucket.input.id
  block_public_acls = true
  block_public_policy = true
  ignore_public_acls = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_public_access_block" "output" {
  bucket = aws_s3_bucket.output.id
  block_public_acls = true
  block_public_policy = true
  ignore_public_acls = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_versioning" "output" {
  bucket = aws_s3_bucket.output.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_lifecycle_configuration" "input" {
  bucket = aws_s3_bucket.input.id
  rule {
    id = "expire-input-after-seven-days"
    status = "Enabled"
    expiration { days = 7 }
    filter { prefix = "" }
  }
}
resource "google_storage_bucket" "input" {
  name = "${var.project_prefix}-gcp-input-${local.suffix}"
  location = var.gcp_region
  uniform_bucket_level_access = true
  public_access_prevention = "enforced"
  force_destroy = var.force_destroy
  lifecycle_rule {
    action { type = "Delete" }
    condition { age = 7 }
  }
  labels = { project = var.project_prefix, purpose = "input" }
}
resource "google_storage_bucket" "output" {
  name = "${var.project_prefix}-gcp-output-${local.suffix}"
  location = var.gcp_region
  uniform_bucket_level_access = true
  public_access_prevention = "enforced"
  force_destroy = var.force_destroy
  versioning { enabled = true }
  labels = { project = var.project_prefix, purpose = "output" }
}
