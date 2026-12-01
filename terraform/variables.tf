variable "project_prefix" {
  description = "Lowercase prefix used for bucket names."
  type = string
  default = "attendance-pipeline"
}
variable "aws_region" { type = string, default = "ap-south-1" }
variable "gcp_region" { type = string, default = "asia-south1" }
variable "gcp_project_id" {
  description = "Google Cloud project ID."
  type = string
}
variable "force_destroy" {
  description = "Allow Terraform to delete non-empty buckets. Defaults to false."
  type = bool
  default = false
}
