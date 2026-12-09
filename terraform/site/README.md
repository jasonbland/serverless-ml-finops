# Showcase site — S3 + CloudFront (standalone workspace)

Serves the capstone showcase deck in [`../../presentation/`](../../presentation/) from a
private S3 bucket behind CloudFront (HTTPS, compression, SigV4 Origin Access Control).

This is a **separate Terraform workspace** from the inference pipeline in [`../`](../): it
keeps its own state, so `terraform destroy` on the pipeline never affects the site, and
vice versa.

## Deploy

```bash
cd terraform/site
terraform init
terraform apply
# → outputs.showcase_url = https://<id>.cloudfront.net/
```

The `apply` uploads every file under `presentation/` to S3 with the correct content type
and provisions the CDN. First distribution rollout takes a few minutes.

## Update content

After editing the deck, re-apply to re-upload changed files (etag-tracked), then invalidate
the CloudFront cache:

```bash
terraform apply
aws cloudfront create-invalidation \
  --distribution-id "$(terraform output -raw cloudfront_distribution_id)" \
  --paths '/*'
```

## Tear down

```bash
terraform destroy
```

## Cost

A static site on CloudFront + S3 is a few cents per month at portfolio traffic — low enough
to leave running as a living portfolio artifact. The `PriceClass_100` setting restricts edge
locations to North America and Europe for the cheapest tier.
