"""
SageMaker Inference Script
Handles model loading and real-time predictions
"""
import os
import json
import joblib
import numpy as np
import pandas as pd
from io import StringIO

def model_fn(model_dir):
    """
    Load model for inference
    This function is called by SageMaker when the endpoint starts
    """
    print(f"🔄 Loading model from {model_dir}")
    
    try:
        # Load the main model
        model_path = os.path.join(model_dir, "model.pkl")
        model = joblib.load(model_path)
        print(f"✅ Model loaded: {type(model).__name__}")
        
        # Load model info if available
        info_path = os.path.join(model_dir, "model_info.json")
        if os.path.exists(info_path):
            with open(info_path, "r") as f:
                model_info = json.load(f)
                print(f"📋 Model info: {model_info}")
        
        return model
        
    except Exception as e:
        print(f"❌ Error loading model: {str(e)}")
        raise e

def input_fn(request_body, request_content_type):
    """
    Parse input data for inference
    This function is called to parse the input data before prediction
    """
    print(f"🔄 Processing input: {request_content_type}")
    
    try:
        if request_content_type == "text/csv":
            # Parse CSV input
            df = pd.read_csv(StringIO(request_body))
            print(f"📊 Input data shape: {df.shape}")
            return df
            
        elif request_content_type == "application/json":
            # Parse JSON input
            data = json.loads(request_body)
            
            if "instances" in data:
                # Multiple instances
                df = pd.DataFrame(data["instances"])
            elif "data" in data:
                # Single instance with data key
                df = pd.DataFrame([data["data"]])
            else:
                # Direct data
                df = pd.DataFrame([data])
                
            print(f"📊 Input data shape: {df.shape}")
            return df
            
        else:
            raise ValueError(f"Unsupported content type: {request_content_type}")
            
    except Exception as e:
        print(f"❌ Error parsing input: {str(e)}")
        raise e

def predict_fn(input_data, model):
    """
    Make predictions using the loaded model
    This function is called to make predictions on the input data
    """
    print(f"🔄 Making predictions on {len(input_data)} samples")
    
    try:
        # Make predictions
        predictions = model.predict(input_data)
        print(f"✅ Predictions completed: {len(predictions)} results")
        
        # Get prediction probabilities for classification models
        if hasattr(model, "predict_proba"):
            try:
                probabilities = model.predict_proba(input_data)
                print("📊 Probabilities computed")
                return {
                    "predictions": predictions.tolist(),
                    "probabilities": probabilities.tolist()
                }
            except:
                pass
        
        return predictions.tolist()
        
    except Exception as e:
        print(f"❌ Error making predictions: {str(e)}")
        raise e

def output_fn(prediction, accept):
    """
    Format the prediction output
    This function is called to format the prediction results
    """
    print(f"🔄 Formatting output: {accept}")
    
    try:
        if accept == "application/json":
            if isinstance(prediction, dict):
                # Return full prediction object with probabilities
                return json.dumps(prediction), accept
            else:
                # Return simple predictions
                return json.dumps({"predictions": prediction}), accept
                
        elif accept == "text/csv":
            if isinstance(prediction, dict):
                # Convert predictions to CSV
                df = pd.DataFrame({"prediction": prediction["predictions"]})
                if "probabilities" in prediction:
                    proba_df = pd.DataFrame(
                        prediction["probabilities"], 
                        columns=[f"prob_class_{i}" for i in range(len(prediction["probabilities"][0]))]
                    )
                    df = pd.concat([df, proba_df], axis=1)
            else:
                df = pd.DataFrame({"prediction": prediction})
            
            return df.to_csv(index=False), accept
            
        else:
            # Default to JSON
            return json.dumps({"predictions": prediction}), "application/json"
            
    except Exception as e:
        print(f"❌ Error formatting output: {str(e)}")
        # Return simple JSON on error
        return json.dumps({"error": str(e)}), "application/json"

# Health check endpoint
def ping():
    """
    Health check for the model server
    """
    return "", 200
