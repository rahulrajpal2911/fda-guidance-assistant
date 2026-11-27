output "api_invoke_url" {
  description = "Base URL for the REST API"
  value       = "${aws_api_gateway_stage.prod.invoke_url}"
}

output "cloudfront_domain" {
  description = "CloudFront distribution domain"
  value       = aws_cloudfront_distribution.site.domain_name
}

output "cognito_user_pool_id" {
  description = "Cognito User Pool ID"
  value       = aws_cognito_user_pool.main.id
}

output "cognito_client_id" {
  description = "Cognito App Client ID"
  value       = aws_cognito_user_pool_client.web.id
}

output "corpus_bucket" {
  description = "S3 bucket for FDA PDFs"
  value       = var.corpus_bucket_name
}

output "log_bucket" {
  description = "S3 bucket for request logs"
  value       = aws_s3_bucket.logs.id
}
