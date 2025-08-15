# General variables
variable "aws_region" {
  description = "AWS region for resources"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Name of the ML project"
  type        = string
  default     = "trafilea-ml"
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
  
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be one of: dev, staging, prod."
  }
}

# SageMaker instance configurations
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

# Pipeline configuration
variable "model_package_group_name" {
  description = "Name for the SageMaker Model Package Group"
  type        = string
  default     = "TrafileaMLModelGroup"
}

variable "pipeline_name" {
  description = "Name for the SageMaker Pipeline"
  type        = string
  default     = "TrafileaSageMakerPipeline"
}

# Monitoring and alerting
variable "enable_model_monitoring" {
  description = "Enable SageMaker Model Monitor"
  type        = bool
  default     = true
}

variable "enable_pipeline_notifications" {
  description = "Enable SNS notifications for pipeline events"
  type        = bool
  default     = true
}

variable "notification_email" {
  description = "Email for pipeline notifications"
  type        = string
  default     = ""
}
