"""
SageMaker Endpoint Deployment Script
Handles model deployment and endpoint management
"""
import boto3
import sagemaker
from sagemaker.sklearn.model import SKLearnModel
from sagemaker.predictor import Predictor
import json
import time
from datetime import datetime

class SageMakerEndpointManager:
    def __init__(self, region_name='us-east-1', role=None):
        """
        Initialize the SageMaker endpoint manager
        """
        self.sagemaker_session = sagemaker.Session()
        self.region = region_name
        self.role = role or sagemaker.get_execution_role()
        self.sm_client = boto3.client('sagemaker', region_name=region_name)
        
    def deploy_model(self, 
                    model_data_url,
                    endpoint_name=None,
                    instance_type='ml.t2.medium',
                    initial_instance_count=1,
                    framework_version='1.0-1',
                    python_version='py3'):
        """
        Deploy a model to SageMaker endpoint
        """
        if not endpoint_name:
            timestamp = datetime.now().strftime('%Y-%m-%d-%H-%M-%S')
            endpoint_name = f"trafilea-ml-endpoint-{timestamp}"
        
        print(f"🚀 Deploying model to endpoint: {endpoint_name}")
        print(f"Model data: {model_data_url}")
        print(f"Instance type: {instance_type}")
        
        try:
            # Create SKLearn model
            model = SKLearnModel(
                model_data=model_data_url,
                role=self.role,
                entry_point='inference.py',
                source_dir='src/inference',
                framework_version=framework_version,
                py_version=python_version,
                sagemaker_session=self.sagemaker_session
            )
            
            # Deploy the model
            print("🔄 Starting deployment...")
            predictor = model.deploy(
                initial_instance_count=initial_instance_count,
                instance_type=instance_type,
                endpoint_name=endpoint_name
            )
            
            print(f"✅ Model deployed successfully!")
            print(f"📍 Endpoint name: {endpoint_name}")
            print(f"🔗 Endpoint URL: {predictor.endpoint_name}")
            
            return predictor, endpoint_name
            
        except Exception as e:
            print(f"❌ Deployment failed: {str(e)}")
            raise e
    
    def test_endpoint(self, endpoint_name, test_data=None):
        """
        Test the deployed endpoint
        """
        print(f"🧪 Testing endpoint: {endpoint_name}")
        
        try:
            # Create predictor
            predictor = Predictor(
                endpoint_name=endpoint_name,
                sagemaker_session=self.sagemaker_session
            )
            
            # Default test data if none provided
            if test_data is None:
                test_data = {
                    "instances": [
                        [1.0, 2.0, 3.0, 4.0],
                        [2.0, 3.0, 4.0, 5.0]
                    ]
                }
            
            # Test with JSON
            print("🔄 Testing with JSON input...")
            result = predictor.predict(
                data=json.dumps(test_data),
                content_type='application/json'
            )
            
            print(f"✅ Test successful!")
            print(f"📊 Result: {result}")
            
            return result
            
        except Exception as e:
            print(f"❌ Test failed: {str(e)}")
            raise e
    
    def get_endpoint_status(self, endpoint_name):
        """
        Get endpoint status and metrics
        """
        try:
            response = self.sm_client.describe_endpoint(EndpointName=endpoint_name)
            
            status_info = {
                'endpoint_name': endpoint_name,
                'status': response['EndpointStatus'],
                'creation_time': response['CreationTime'],
                'last_modified': response['LastModifiedTime'],
                'instance_type': response['ProductionVariants'][0]['InstanceType'],
                'current_weight': response['ProductionVariants'][0]['CurrentWeight'],
                'desired_weight': response['ProductionVariants'][0]['DesiredWeight']
            }
            
            print(f"📊 Endpoint Status: {status_info['status']}")
            return status_info
            
        except Exception as e:
            print(f"❌ Error getting endpoint status: {str(e)}")
            return None
    
    def update_endpoint(self, endpoint_name, new_model_data_url, 
                       instance_type=None, instance_count=None):
        """
        Update existing endpoint with new model
        """
        print(f"🔄 Updating endpoint: {endpoint_name}")
        
        try:
            # Create new model
            timestamp = datetime.now().strftime('%Y-%m-%d-%H-%M-%S')
            model_name = f"trafilea-ml-model-{timestamp}"
            
            model = SKLearnModel(
                model_data=new_model_data_url,
                role=self.role,
                entry_point='inference.py',
                source_dir='src/inference',
                framework_version='1.0-1',
                py_version='py3',
                name=model_name,
                sagemaker_session=self.sagemaker_session
            )
            
            # Create endpoint configuration
            config_name = f"trafilea-ml-config-{timestamp}"
            
            if not instance_type:
                # Get current instance type
                current_status = self.get_endpoint_status(endpoint_name)
                instance_type = current_status['instance_type']
            
            endpoint_config = model.create_endpoint_config(
                endpoint_config_name=config_name,
                instance_type=instance_type,
                initial_instance_count=instance_count or 1
            )
            
            # Update endpoint
            self.sm_client.update_endpoint(
                EndpointName=endpoint_name,
                EndpointConfigName=config_name
            )
            
            print(f"✅ Endpoint update initiated!")
            print(f"📝 New config: {config_name}")
            
            return config_name
            
        except Exception as e:
            print(f"❌ Update failed: {str(e)}")
            raise e
    
    def delete_endpoint(self, endpoint_name, delete_config=True, delete_model=True):
        """
        Delete endpoint and optionally its configuration and model
        """
        print(f"🗑️ Deleting endpoint: {endpoint_name}")
        
        try:
            # Get endpoint info before deletion
            endpoint_info = self.sm_client.describe_endpoint(EndpointName=endpoint_name)
            config_name = endpoint_info['EndpointConfigName']
            
            # Delete endpoint
            self.sm_client.delete_endpoint(EndpointName=endpoint_name)
            print(f"✅ Endpoint {endpoint_name} deleted")
            
            if delete_config:
                # Get config info for model name
                if delete_model:
                    try:
                        config_info = self.sm_client.describe_endpoint_config(
                            EndpointConfigName=config_name
                        )
                        model_name = config_info['ProductionVariants'][0]['ModelName']
                        
                        # Delete model
                        self.sm_client.delete_model(ModelName=model_name)
                        print(f"✅ Model {model_name} deleted")
                    except:
                        print("⚠️ Could not delete model")
                
                # Delete endpoint config
                self.sm_client.delete_endpoint_config(EndpointConfigName=config_name)
                print(f"✅ Endpoint config {config_name} deleted")
            
            print("🧹 Cleanup completed!")
            
        except Exception as e:
            print(f"❌ Deletion failed: {str(e)}")
            raise e
    
    def list_endpoints(self):
        """
        List all endpoints
        """
        try:
            response = self.sm_client.list_endpoints()
            endpoints = response['Endpoints']
            
            print(f"📋 Found {len(endpoints)} endpoints:")
            for endpoint in endpoints:
                print(f"  • {endpoint['EndpointName']} - {endpoint['EndpointStatus']}")
            
            return endpoints
            
        except Exception as e:
            print(f"❌ Error listing endpoints: {str(e)}")
            return []

def main():
    """
    Example usage of the endpoint manager
    """
    manager = SageMakerEndpointManager()
    
    # Example: Deploy a model
    # model_data_url = "s3://your-bucket/path/to/model.tar.gz"
    # predictor, endpoint_name = manager.deploy_model(model_data_url)
    
    # Example: Test endpoint
    # manager.test_endpoint(endpoint_name)
    
    # Example: List all endpoints
    manager.list_endpoints()

if __name__ == "__main__":
    main()
