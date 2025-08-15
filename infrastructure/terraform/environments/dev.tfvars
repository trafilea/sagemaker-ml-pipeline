# Development environment configuration
environment = "dev"
aws_region  = "us-east-1"

# Project configuration
project_name = "trafilea-ml"

# Instance types (smaller for dev)
processing_instance_type = "ml.t3.medium"
training_instance_type   = "ml.t3.medium"
endpoint_instance_type   = "ml.t2.medium"

# Pipeline configuration
pipeline_name              = "TrafileaMLPipeline-Dev"
model_package_group_name   = "TrafileaMLModelGroup-Dev"

# Monitoring and notifications
enable_model_monitoring      = false
enable_pipeline_notifications = true
notification_email          = "devops@trafilea.com"

# SageMaker Studio (optional for dev)
create_sagemaker_domain = false
