# Production environment configuration
environment = "prod"
aws_region  = "us-east-1"

# Project configuration
project_name = "trafilea-ml"

# Instance types (production-ready)
processing_instance_type = "ml.m5.xlarge"
training_instance_type   = "ml.m5.xlarge"
endpoint_instance_type   = "ml.m5.large"

# Pipeline configuration
pipeline_name              = "TrafileaMLPipeline-Prod"
model_package_group_name   = "TrafileaMLModelGroup-Prod"

# Monitoring and notifications
enable_model_monitoring      = true
enable_pipeline_notifications = true
notification_email          = "mlops@trafilea.com"

# SageMaker Studio (enabled for prod)
create_sagemaker_domain = true
