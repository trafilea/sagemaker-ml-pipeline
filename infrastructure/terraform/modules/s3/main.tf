# S3 bucket for ML artifacts
resource "aws_s3_bucket" "mlops_bucket" {
  bucket = var.bucket_name
  
  tags = merge(var.tags, {
    Name = var.bucket_name
    Type = "MLOps-Artifacts"
  })
}

# Bucket versioning
resource "aws_s3_bucket_versioning" "mlops_bucket_versioning" {
  bucket = aws_s3_bucket.mlops_bucket.id
  versioning_configuration {
    status = "Enabled"
  }
}

# Bucket encryption
resource "aws_s3_bucket_server_side_encryption_configuration" "mlops_bucket_encryption" {
  bucket = aws_s3_bucket.mlops_bucket.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
    bucket_key_enabled = true
  }
}

# Block public access
resource "aws_s3_bucket_public_access_block" "mlops_bucket_pab" {
  bucket = aws_s3_bucket.mlops_bucket.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Lifecycle configuration
resource "aws_s3_bucket_lifecycle_configuration" "mlops_bucket_lifecycle" {
  bucket = aws_s3_bucket.mlops_bucket.id

  rule {
    id     = "ml_artifacts_lifecycle"
    status = "Enabled"

    # Move old training artifacts to IA after 30 days
    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }

    # Move to Glacier after 90 days
    transition {
      days          = 90
      storage_class = "GLACIER"
    }

    # Delete old temporary files
    expiration {
      days = 365
    }

    # Clean up incomplete multipart uploads
    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }

    # Apply to temporary and processing files
    filter {
      prefix = "temp/"
    }
  }

  rule {
    id     = "model_artifacts_retention"
    status = "Enabled"

    # Keep model artifacts longer but move to cheaper storage
    transition {
      days          = 60
      storage_class = "STANDARD_IA"
    }

    transition {
      days          = 180
      storage_class = "GLACIER"
    }

    # Keep model artifacts for 2 years
    expiration {
      days = 730
    }

    filter {
      prefix = "models/"
    }
  }
}

# Create standard folder structure
resource "aws_s3_object" "folder_structure" {
  for_each = toset([
    "input-data/",
    "models/",
    "pipeline-artifacts/",
    "batch-transform/",
    "monitoring/",
    "temp/",
    "notebooks/",
    "logs/"
  ])

  bucket = aws_s3_bucket.mlops_bucket.id
  key    = each.value
  
  tags = var.tags
}
