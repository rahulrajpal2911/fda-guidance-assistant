variable "region" {
  description = "AWS region"
  type        = string
  default     = "ap-south-1"
}

variable "knowledge_base_id" {
  description = "Bedrock knowledge base ID (the knowledge base is created in the console)"
  type        = string
}

variable "claude_model_id" {
  description = "Bedrock model or inference profile ID used for answers (name kept from the original Claude plan)"
  type        = string
  default     = "in.anthropic.claude-haiku-4-5-20251001-v1:0"
}

variable "retrieval_top_k" {
  description = "Number of KB passages to retrieve"
  type        = number
  default     = 5
}

variable "score_threshold" {
  description = "Minimum relevance score to include a passage"
  type        = number
  default     = 0.40
}

variable "alert_email" {
  description = "Email address for budget and alarm notifications"
  type        = string
}

variable "corpus_bucket_name" {
  description = "Existing S3 bucket that is the knowledge base's data source"
  type        = string
  default     = "fda-corpus-a4fd60"
}
