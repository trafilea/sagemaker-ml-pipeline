# S3 outputs
output "s3_bucket_name" {
  description = "Name of the S3 bucket for ML artifacts"
  value       = module.s3_mlops.bucket_name
}

output "s3_bucket_arn" {
  description = "ARN of the S3 bucket for ML artifacts"
  value       = module.s3_mlops.bucket_arn
}

# IAM outputs
output "sagemaker_execution_role_arn" {
  description = "ARN of the SageMaker execution role"
  value       = module.iam_sagemaker.sagemaker_execution_role_arn
}

output "sagemaker_execution_role_name" {
  description = "Name of the SageMaker execution role"
  value       = module.iam_sagemaker.sagemaker_execution_role_name
}

# SageMaker outputs
output "model_package_group_name" {
  description = "Name of the SageMaker Model Package Group"
  value       = module.sagemaker.model_package_group_name
}

output "model_package_group_arn" {
  description = "ARN of the SageMaker Model Package Group"
  value       = module.sagemaker.model_package_group_arn
}

output "pipeline_name" {
  description = "Name of the SageMaker Pipeline"
  value       = module.sagemaker.pipeline_name
}

# Environment configuration
output "environment" {
  description = "Environment name"
  value       = var.environment
}

output "region" {
  description = "AWS region"
  value       = var.aws_region
}

# Quick start commands
output "pipeline_execution_command" {
  description = "Command to execute the pipeline"
  value = "aws sagemaker start-pipeline-execution --pipeline-name ${module.sagemaker.pipeline_name} --region ${var.aws_region}"
}

output "model_registry_url" {
  description = "URL to view the model registry in SageMaker Studio"
  value = "https://${var.aws_region}.console.aws.amazon.com/sagemaker/home?region=${var.aws_region}#/model-packages"
}
