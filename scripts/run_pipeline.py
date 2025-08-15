#!/usr/bin/env python3
"""
Script to execute SageMaker Pipeline
"""
import boto3
import json
import argparse
import time
from datetime import datetime
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from pipeline.sagemaker_pipeline import get_pipeline

def run_pipeline(
    region='us-east-1',
    role=None,
    bucket=None,
    pipeline_name="TrafileaSageMakerPipeline",
    execution_display_name=None,
    wait_for_completion=False,
    input_data_url=None
):
    """
    Execute SageMaker Pipeline
    """
    print(f"🚀 Starting SageMaker Pipeline execution...")
    print(f"Region: {region}")
    print(f"Pipeline: {pipeline_name}")
    
    try:
        # Create SageMaker client
        sm_client = boto3.client('sagemaker', region_name=region)
        
        # Get pipeline definition
        pipeline = get_pipeline(
            region=region,
            role=role,
            default_bucket=bucket,
            pipeline_name=pipeline_name
        )
        
        print(f"📋 Pipeline definition created")
        
        # Upsert (create or update) pipeline
        print(f"🔄 Upserting pipeline...")
        pipeline.upsert(role_arn=role)
        print(f"✅ Pipeline upserted successfully")
        
        # Prepare execution parameters
        execution_params = {}
        if input_data_url:
            execution_params['InputDataUrl'] = input_data_url
        
        # Generate execution display name
        if not execution_display_name:
            timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
            execution_display_name = f"execution-{timestamp}"
        
        # Start pipeline execution
        print(f"▶️ Starting execution: {execution_display_name}")
        execution = pipeline.start(
            parameters=execution_params,
            execution_display_name=execution_display_name
        )
        
        execution_arn = execution.arn
        print(f"✅ Pipeline execution started!")
        print(f"📝 Execution ARN: {execution_arn}")
        
        # Get execution details
        execution_name = execution_arn.split('/')[-1]
        
        if wait_for_completion:
            print(f"⏳ Waiting for completion...")
            
            while True:
                response = sm_client.describe_pipeline_execution(
                    PipelineExecutionArn=execution_arn
                )
                
                status = response['PipelineExecutionStatus']
                print(f"📊 Status: {status}")
                
                if status in ['Succeeded', 'Failed', 'Stopped']:
                    break
                    
                time.sleep(30)  # Wait 30 seconds before checking again
            
            if status == 'Succeeded':
                print(f"🎉 Pipeline execution completed successfully!")
            else:
                print(f"❌ Pipeline execution failed with status: {status}")
                return False
        
        # Print useful information
        print(f"\n📋 Execution Summary:")
        print(f"  • Execution Name: {execution_name}")
        print(f"  • Execution ARN: {execution_arn}")
        print(f"  • Pipeline Name: {pipeline_name}")
        print(f"  • Region: {region}")
        
        print(f"\n🔗 Useful Commands:")
        print(f"  • Check status: aws sagemaker describe-pipeline-execution --pipeline-execution-arn {execution_arn}")
        print(f"  • List executions: aws sagemaker list-pipeline-executions --pipeline-name {pipeline_name}")
        print(f"  • View in console: https://{region}.console.aws.amazon.com/sagemaker/home?region={region}#/pipelines")
        
        return True
        
    except Exception as e:
        print(f"❌ Error executing pipeline: {str(e)}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Execute SageMaker Pipeline')
    
    parser.add_argument('--region', 
                       default='us-east-1',
                       help='AWS region')
    
    parser.add_argument('--role', 
                       help='SageMaker execution role ARN')
    
    parser.add_argument('--bucket', 
                       help='S3 bucket for artifacts')
    
    parser.add_argument('--pipeline-name', 
                       default='TrafileaSageMakerPipeline',
                       help='Pipeline name')
    
    parser.add_argument('--execution-name', 
                       help='Execution display name')
    
    parser.add_argument('--input-data', 
                       help='S3 URL for input data')
    
    parser.add_argument('--wait', 
                       action='store_true',
                       help='Wait for completion')
    
    parser.add_argument('--config', 
                       help='Configuration file (JSON)')
    
    args = parser.parse_args()
    
    # Load config file if provided
    if args.config:
        with open(args.config, 'r') as f:
            config = json.load(f)
            
        # Override args with config values
        for key, value in config.items():
            if hasattr(args, key) and getattr(args, key) is None:
                setattr(args, key, value)
    
    # Execute pipeline
    success = run_pipeline(
        region=args.region,
        role=args.role,
        bucket=args.bucket,
        pipeline_name=args.pipeline_name,
        execution_display_name=args.execution_name,
        wait_for_completion=args.wait,
        input_data_url=args.input_data
    )
    
    if success:
        print(f"✅ Pipeline execution initiated successfully!")
        sys.exit(0)
    else:
        print(f"❌ Pipeline execution failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
