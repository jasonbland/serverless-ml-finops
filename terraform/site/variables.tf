variable "region" {
  description = "AWS region for the S3 origin bucket."
  type        = string
  default     = "us-east-1"
}

variable "project_tag" {
  description = "Cost-allocation tag applied to all resources (matches the pipeline's Project tag)."
  type        = string
  default     = "capstone"
}

variable "bucket_prefix" {
  description = "Prefix for the globally-unique S3 origin bucket name; a random suffix is appended."
  type        = string
  default     = "serverless-ml-finops-showcase"
}
