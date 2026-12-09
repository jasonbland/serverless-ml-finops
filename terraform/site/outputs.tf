output "showcase_url" {
  description = "Public HTTPS URL of the capstone showcase deck."
  value       = "https://${aws_cloudfront_distribution.site.domain_name}/"
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID (use for cache invalidation after content updates)."
  value       = aws_cloudfront_distribution.site.id
}

output "origin_bucket" {
  description = "S3 origin bucket name."
  value       = aws_s3_bucket.site.id
}
