variable "project_name" {
  description = "Name of the ML project"
  type        = string
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
}

variable "sagemaker_execution_role" {
  description = "ARN of the SageMaker execution role"
  type        = string
}

variable "artifacts_bucket" {
  description = "Name of the S3 bucket for ML artifacts"
  type        = string
}

variable "processing_instance_type" {
  description = "Instance type for SageMaker Processing jobs"
  type        = string
  default     = "ml.m5.xlarge"
}

variable "training_instance_type" {
  description = "Instance type for SageMaker Training jobs"
  type        = string
  default     = "ml.m5.xlarge"
}

variable "endpoint_instance_type" {
  description = "Instance type for SageMaker Endpoints"
  type        = string
  default     = "ml.t2.medium"
}

variable "pipeline_name" {
  description = "Name for the SageMaker Pipeline"
  type        = string
  default     = "TrafileaSageMakerPipeline"
}

variable "create_sagemaker_domain" {
  description = "Whether to create SageMaker Domain for Studio"
  type        = bool
  default     = false
}

variable "vpc_id" {
  description = "VPC ID for SageMaker Domain (required if create_sagemaker_domain is true)"
  type        = string
  default     = ""
}

variable "subnet_ids" {
  description = "Subnet IDs for SageMaker Domain (required if create_sagemaker_domain is true)"
  type        = list(string)
  default     = []
}

variable "enable_notifications" {
  description = "Enable SNS notifications for pipeline events"
  type        = bool
  default     = true
}

variable "notification_email" {
  description = "Email for pipeline notifications"
  type        = string
  default     = ""
}

variable "log_retention_days" {
  description = "CloudWatch log retention in days"
  type        = number
  default     = 30
}

variable "enable_model_monitoring" {
  description = "Enable SageMaker Model Monitor"
  type        = bool
  default     = false
}

variable "model_endpoint_name" {
  description = "Name of the model endpoint for monitoring"
  type        = string
  default     = ""
}

variable "tags" {
  description = "Tags to apply to resources"
  type        = map(string)
  default     = {}
}
