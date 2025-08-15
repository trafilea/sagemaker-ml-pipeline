# SageMaker ML Pipeline Makefile

.PHONY: help install install-dev test lint format clean setup-env deploy-infra run-pipeline

# Variables
PYTHON := python3
PIP := pip3
TERRAFORM := terraform
ENV := dev
REGION := us-east-1

# Help target
help:
	@echo "🚀 SageMaker ML Pipeline - Available commands:"
	@echo ""
	@echo "Development:"
	@echo "  install          Install production dependencies"
	@echo "  install-dev      Install development dependencies"
	@echo "  setup-env        Setup development environment"
	@echo "  test            Run tests"
	@echo "  lint            Run linting"
	@echo "  format          Format code"
	@echo "  clean           Clean build artifacts"
	@echo ""
	@echo "Infrastructure:"
	@echo "  deploy-infra     Deploy infrastructure with Terraform"
	@echo "  destroy-infra    Destroy infrastructure"
	@echo "  plan-infra       Plan infrastructure changes"
	@echo ""
	@echo "Pipeline:"
	@echo "  run-pipeline     Execute SageMaker pipeline"
	@echo "  create-pipeline  Create/update pipeline definition"
	@echo "  list-executions  List pipeline executions"
	@echo ""
	@echo "Data:"
	@echo "  upload-data      Upload sample data to S3"
	@echo "  download-data    Download data from S3"
	@echo ""
	@echo "Environment variables:"
	@echo "  ENV=dev/staging/prod (default: dev)"
	@echo "  REGION=us-east-1 (default: us-east-1)"

# Development targets
install:
	$(PIP) install -r requirements.txt

install-dev:
	$(PIP) install -r requirements.txt
	$(PIP) install -e ".[dev]"

setup-env:
	@echo "🔧 Setting up development environment..."
	$(PYTHON) -m venv venv
	@echo "📝 Activate with: source venv/bin/activate"
	@echo "📦 Then run: make install-dev"

test:
	@echo "🧪 Running tests..."
	pytest tests/ -v

lint:
	@echo "🔍 Running linting..."
	flake8 src/ tests/
	mypy src/

format:
	@echo "🎨 Formatting code..."
	black src/ tests/ scripts/
	isort src/ tests/ scripts/

clean:
	@echo "🧹 Cleaning build artifacts..."
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .coverage
	rm -rf htmlcov/
	find . -type d -name __pycache__ -delete
	find . -type f -name "*.pyc" -delete

# Infrastructure targets
deploy-infra:
	@echo "🏗️ Deploying infrastructure for $(ENV)..."
	cd infrastructure/terraform && \
	$(TERRAFORM) init && \
	$(TERRAFORM) plan -var-file="environments/$(ENV).tfvars" && \
	$(TERRAFORM) apply -var-file="environments/$(ENV).tfvars" -auto-approve

plan-infra:
	@echo "📋 Planning infrastructure for $(ENV)..."
	cd infrastructure/terraform && \
	$(TERRAFORM) init && \
	$(TERRAFORM) plan -var-file="environments/$(ENV).tfvars"

destroy-infra:
	@echo "💥 Destroying infrastructure for $(ENV)..."
	cd infrastructure/terraform && \
	$(TERRAFORM) destroy -var-file="environments/$(ENV).tfvars" -auto-approve

# Pipeline targets
run-pipeline:
	@echo "▶️ Running SageMaker pipeline for $(ENV)..."
	$(PYTHON) scripts/run_pipeline.py \
		--config configs/$(ENV)/pipeline_config.json \
		--region $(REGION)

create-pipeline:
	@echo "📋 Creating pipeline definition..."
	$(PYTHON) -c "from src.pipeline.sagemaker_pipeline import get_pipeline; \
		pipeline = get_pipeline(region='$(REGION)'); \
		pipeline.upsert()"

list-executions:
	@echo "📊 Listing pipeline executions..."
	aws sagemaker list-pipeline-executions \
		--pipeline-name TrafileaMLPipeline-$(ENV) \
		--region $(REGION) \
		--max-results 10

# Data targets
upload-data:
	@echo "📤 Uploading sample data..."
	@if [ ! -f "data/sample_dataset.csv" ]; then \
		echo "❌ No sample data found. Create data/sample_dataset.csv first"; \
		exit 1; \
	fi
	aws s3 cp data/sample_dataset.csv \
		s3://trafilea-ml-mlops-$(ENV)-$$(aws sts get-caller-identity --query Account --output text)/input-data/dataset.csv \
		--region $(REGION)

download-data:
	@echo "📥 Downloading data from S3..."
	aws s3 sync \
		s3://trafilea-ml-mlops-$(ENV)-$$(aws sts get-caller-identity --query Account --output text)/input-data/ \
		data/ \
		--region $(REGION)

# Notebook targets
start-jupyter:
	@echo "📓 Starting Jupyter Lab..."
	jupyter lab --ip=0.0.0.0 --port=8888 --allow-root

# Docker targets (optional)
build-docker:
	@echo "🐳 Building Docker image..."
	docker build -t sagemaker-ml-pipeline:latest .

run-docker:
	@echo "🐳 Running Docker container..."
	docker run -it --rm \
		-v $(PWD):/workspace \
		-w /workspace \
		sagemaker-ml-pipeline:latest

# AWS targets
check-aws:
	@echo "🔍 Checking AWS configuration..."
	aws sts get-caller-identity
	aws configure list

list-s3-buckets:
	@echo "📋 Listing S3 buckets..."
	aws s3 ls | grep trafilea-ml

# Monitoring targets
check-pipeline-status:
	@echo "📊 Checking pipeline status..."
	aws sagemaker describe-pipeline \
		--pipeline-name TrafileaMLPipeline-$(ENV) \
		--region $(REGION)

view-logs:
	@echo "📋 Recent CloudWatch logs..."
	aws logs describe-log-groups \
		--log-group-name-prefix "/aws/sagemaker/trafilea-ml-$(ENV)" \
		--region $(REGION)
