# Standalone workspace — independent of the inference pipeline in ../.
# Has its own state, so `terraform destroy` on the pipeline never touches the site,
# and tearing down the site never touches the pipeline.
terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = ">= 3.5"
    }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project   = var.project_tag
      Component = "showcase-site"
      ManagedBy = "terraform"
    }
  }
}
