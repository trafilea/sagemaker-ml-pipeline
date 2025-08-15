# SageMaker Model Package Group for model registry
resource "aws_sagemaker_model_package_group" "ml_model_group" {
  model_package_group_name        = "${var.project_name}-model-group-${var.environment}"
  model_package_group_description = "Model package group for ${var.project_name} in ${var.environment}"

  tags = merge(var.tags, {
    Name = "${var.project_name}-model-group-${var.environment}"
  })
}

# SageMaker Domain (for SageMaker Studio)
resource "aws_sagemaker_domain" "ml_domain" {
  count       = var.create_sagemaker_domain ? 1 : 0
  domain_name = "${var.project_name}-domain-${var.environment}"
  auth_mode   = "IAM"
  vpc_id      = var.vpc_id
  subnet_ids  = var.subnet_ids

  default_user_settings {
    execution_role = var.sagemaker_execution_role
    
    # Security settings
    sharing_settings {
      notebook_output_option = "Allowed"
      s3_output_path         = "s3://${var.artifacts_bucket}/studio-notebooks/"
    }

    # Jupyter server app settings
    jupyter_server_app_settings {
      default_resource_spec {
        instance_type       = "ml.t3.medium"
        sagemaker_image_arn = "arn:aws:sagemaker:${data.aws_region.current.name}:081325390199:image/datascience-1.0"
      }
    }

    # Kernel gateway app settings  
    kernel_gateway_app_settings {
      default_resource_spec {
        instance_type       = "ml.t3.medium"
        sagemaker_image_arn = "arn:aws:sagemaker:${data.aws_region.current.name}:081325390199:image/datascience-1.0"
      }
    }
  }

  tags = merge(var.tags, {
    Name = "${var.project_name}-domain-${var.environment}"
  })
}

# SageMaker User Profile
resource "aws_sagemaker_user_profile" "ml_user_profile" {
  count               = var.create_sagemaker_domain ? 1 : 0
  domain_id           = aws_sagemaker_domain.ml_domain[0].id
  user_profile_name   = "${var.project_name}-user-${var.environment}"

  user_settings {
    execution_role = var.sagemaker_execution_role
  }

  tags = merge(var.tags, {
    Name = "${var.project_name}-user-${var.environment}"
  })
}

# Data sources
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# SNS Topic for pipeline notifications
resource "aws_sns_topic" "pipeline_notifications" {
  count = var.enable_notifications ? 1 : 0
  name  = "${var.project_name}-pipeline-notifications-${var.environment}"

  tags = merge(var.tags, {
    Name = "${var.project_name}-pipeline-notifications-${var.environment}"
  })
}

# SNS Topic subscription
resource "aws_sns_topic_subscription" "pipeline_email_notification" {
  count     = var.enable_notifications && var.notification_email != "" ? 1 : 0
  topic_arn = aws_sns_topic.pipeline_notifications[0].arn
  protocol  = "email"
  endpoint  = var.notification_email
}

# EventBridge rule for SageMaker pipeline state changes
resource "aws_cloudwatch_event_rule" "pipeline_state_change" {
  count       = var.enable_notifications ? 1 : 0
  name        = "${var.project_name}-pipeline-state-change-${var.environment}"
  description = "Capture SageMaker pipeline state changes"

  event_pattern = jsonencode({
    source      = ["aws.sagemaker"]
    detail-type = ["SageMaker Pipeline Execution Status Change"]
    detail = {
      pipelineName = [var.pipeline_name]
    }
  })

  tags = merge(var.tags, {
    Name = "${var.project_name}-pipeline-state-change-${var.environment}"
  })
}

# EventBridge target for SNS
resource "aws_cloudwatch_event_target" "sns_target" {
  count     = var.enable_notifications ? 1 : 0
  rule      = aws_cloudwatch_event_rule.pipeline_state_change[0].name
  target_id = "SendToSNS"
  arn       = aws_sns_topic.pipeline_notifications[0].arn
}

# CloudWatch Log Group for SageMaker
resource "aws_cloudwatch_log_group" "sagemaker_logs" {
  name              = "/aws/sagemaker/${var.project_name}-${var.environment}"
  retention_in_days = var.log_retention_days

  tags = merge(var.tags, {
    Name = "${var.project_name}-sagemaker-logs-${var.environment}"
  })
}

# Model Monitor Schedule (if enabled)
resource "aws_sagemaker_data_quality_job_definition" "model_quality_monitor" {
  count    = var.enable_model_monitoring ? 1 : 0
  job_definition_name = "${var.project_name}-data-quality-${var.environment}"

  data_quality_app_specification {
    image_uri = "159807026194.dkr.ecr.${data.aws_region.current.name}.amazonaws.com/sagemaker-model-monitor-analyzer"
  }

  data_quality_job_input {
    endpoint_input {
      endpoint_name                = var.model_endpoint_name
      local_path                   = "/opt/ml/processing/input"
      s3_data_distribution_type    = "FullyReplicated"
      s3_input_mode               = "File"
    }
  }

  data_quality_job_output_config {
    monitoring_outputs {
      s3_output {
        s3_uri    = "s3://${var.artifacts_bucket}/monitoring/data-quality/"
        local_path = "/opt/ml/processing/output"
      }
    }
  }

  job_resources {
    cluster_config {
      instance_count    = 1
      instance_type     = var.processing_instance_type
      volume_size_in_gb = 20
    }
  }

  role_arn = var.sagemaker_execution_role

  tags = merge(var.tags, {
    Name = "${var.project_name}-data-quality-${var.environment}"
  })
}
