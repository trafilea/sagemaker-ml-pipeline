output "model_package_group_name" {
  description = "Name of the SageMaker Model Package Group"
  value       = aws_sagemaker_model_package_group.ml_model_group.model_package_group_name
}

output "model_package_group_arn" {
  description = "ARN of the SageMaker Model Package Group"
  value       = aws_sagemaker_model_package_group.ml_model_group.arn
}

output "pipeline_name" {
  description = "Name of the SageMaker Pipeline"
  value       = var.pipeline_name
}

output "sagemaker_domain_id" {
  description = "ID of the SageMaker Domain (if created)"
  value       = var.create_sagemaker_domain ? aws_sagemaker_domain.ml_domain[0].id : null
}

output "sagemaker_domain_url" {
  description = "URL of the SageMaker Domain (if created)"
  value       = var.create_sagemaker_domain ? aws_sagemaker_domain.ml_domain[0].url : null
}

output "sns_topic_arn" {
  description = "ARN of the SNS topic for notifications (if enabled)"
  value       = var.enable_notifications ? aws_sns_topic.pipeline_notifications[0].arn : null
}

output "cloudwatch_log_group_name" {
  description = "Name of the CloudWatch log group"
  value       = aws_cloudwatch_log_group.sagemaker_logs.name
}
