terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# Data sources
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# Local variables
locals {
  account_id = data.aws_caller_identity.current.account_id
  region     = data.aws_region.current.name
  
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "Terraform"
    Team        = "MLOps"
  }
}

# S3 bucket for ML artifacts
module "s3_mlops" {
  source = "./modules/s3"
  
  bucket_name = "${var.project_name}-mlops-${var.environment}-${local.account_id}"
  environment = var.environment
  
  tags = local.common_tags
}

# IAM roles and policies for SageMaker
module "iam_sagemaker" {
  source = "./modules/iam"
  
  project_name = var.project_name
  environment  = var.environment
  bucket_arn   = module.s3_mlops.bucket_arn
  
  tags = local.common_tags
}

# SageMaker resources
module "sagemaker" {
  source = "./modules/sagemaker"
  
  project_name              = var.project_name
  environment              = var.environment
  sagemaker_execution_role = module.iam_sagemaker.sagemaker_execution_role_arn
  artifacts_bucket         = module.s3_mlops.bucket_name
  
  # Pipeline configuration
  processing_instance_type = var.processing_instance_type
  training_instance_type   = var.training_instance_type
  endpoint_instance_type   = var.endpoint_instance_type
  
  tags = local.common_tags
}
