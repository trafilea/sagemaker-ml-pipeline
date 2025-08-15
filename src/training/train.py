"""
SageMaker Training Script
Trains ML model using processed data
"""
import argparse
import os
import warnings
import pandas as pd
import numpy as np
import joblib
import json
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import mean_squared_error, accuracy_score, classification_report
import boto3

warnings.filterwarnings("ignore")

def determine_problem_type(y):
    """
    Determine if it's a classification or regression problem
    """
    unique_values = len(y.unique())
    if unique_values <= 10:  # Assuming classification if <= 10 unique values
        return "classification"
    else:
        return "regression"

def train_model(train_data, validation_data):
    """
    Train the ML model
    """
    print("🔄 Starting model training...")
    
    # Load training data
    print(f"Training data shape: {train_data.shape}")
    print(f"Validation data shape: {validation_data.shape}")
    
    # Separate features and target
    target_column = train_data.columns[-1]
    feature_columns = train_data.columns[:-1]
    
    X_train = train_data[feature_columns]
    y_train = train_data[target_column]
    X_val = validation_data[feature_columns]
    y_val = validation_data[target_column]
    
    print(f"Features: {len(feature_columns)}")
    print(f"Target: {target_column}")
    
    # Determine problem type
    problem_type = determine_problem_type(y_train)
    print(f"Problem type: {problem_type}")
    
    # Select and train model based on problem type
    if problem_type == "classification":
        print("🤖 Training Random Forest Classifier...")
        model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        model.fit(X_train, y_train)
        
        # Evaluate
        train_pred = model.predict(X_train)
        val_pred = model.predict(X_val)
        
        train_accuracy = accuracy_score(y_train, train_pred)
        val_accuracy = accuracy_score(y_val, val_pred)
        
        print(f"Training Accuracy: {train_accuracy:.4f}")
        print(f"Validation Accuracy: {val_accuracy:.4f}")
        
        metrics = {
            "train_accuracy": train_accuracy,
            "validation_accuracy": val_accuracy,
            "problem_type": problem_type
        }
        
        # Classification report
        try:
            class_report = classification_report(y_val, val_pred, output_dict=True)
            metrics["classification_report"] = class_report
        except:
            pass
            
    else:
        print("🤖 Training Random Forest Regressor...")
        model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        model.fit(X_train, y_train)
        
        # Evaluate
        train_pred = model.predict(X_train)
        val_pred = model.predict(X_val)
        
        train_mse = mean_squared_error(y_train, train_pred)
        val_mse = mean_squared_error(y_val, val_pred)
        train_rmse = np.sqrt(train_mse)
        val_rmse = np.sqrt(val_mse)
        
        print(f"Training RMSE: {train_rmse:.4f}")
        print(f"Validation RMSE: {val_rmse:.4f}")
        
        metrics = {
            "train_mse": train_mse,
            "validation_mse": val_mse,
            "train_rmse": train_rmse,
            "validation_rmse": val_rmse,
            "problem_type": problem_type
        }
    
    # Feature importance
    if hasattr(model, 'feature_importances_'):
        feature_importance = dict(zip(feature_columns, model.feature_importances_))
        top_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)[:10]
        
        print("\n📊 Top 10 Feature Importances:")
        for feature, importance in top_features:
            print(f"  {feature}: {importance:.4f}")
        
        metrics["feature_importance"] = feature_importance
    
    return model, metrics

def save_model(model, metrics):
    """
    Save the trained model and metrics
    """
    # Save model
    model_path = os.path.join("/opt/ml/model", "model.pkl")
    joblib.dump(model, model_path)
    print(f"✅ Model saved to {model_path}")
    
    # Save metrics
    metrics_path = os.path.join("/opt/ml/model", "metrics.json")
    with open(metrics_path, "w") as f:
        # Convert numpy types to native Python types for JSON serialization
        json_metrics = {}
        for key, value in metrics.items():
            if isinstance(value, np.integer):
                json_metrics[key] = int(value)
            elif isinstance(value, np.floating):
                json_metrics[key] = float(value)
            else:
                json_metrics[key] = value
        json.dump(json_metrics, f, indent=2)
    
    print(f"✅ Metrics saved to {metrics_path}")
    
    # Save model info for inference
    model_info = {
        "model_type": type(model).__name__,
        "problem_type": metrics.get("problem_type", "unknown"),
        "features_count": len(model.feature_names_in_) if hasattr(model, 'feature_names_in_') else "unknown"
    }
    
    info_path = os.path.join("/opt/ml/model", "model_info.json")
    with open(info_path, "w") as f:
        json.dump(model_info, f, indent=2)
    
    print(f"✅ Model info saved to {info_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    
    # SageMaker specific arguments
    parser.add_argument("--model-dir", type=str, default=os.environ.get("SM_MODEL_DIR"))
    parser.add_argument("--train", type=str, default=os.environ.get("SM_CHANNEL_TRAIN"))
    parser.add_argument("--validation", type=str, default=os.environ.get("SM_CHANNEL_VALIDATION"))
    
    args = parser.parse_args()
    
    print("🚀 Starting SageMaker Training Job...")
    print(f"Model directory: {args.model_dir}")
    print(f"Training data: {args.train}")
    print(f"Validation data: {args.validation}")
    
    try:
        # Load data
        train_data = pd.read_csv(os.path.join(args.train, "train.csv"))
        validation_data = pd.read_csv(os.path.join(args.validation, "validation.csv"))
        
        # Train model
        model, metrics = train_model(train_data, validation_data)
        
        # Save model and metrics
        save_model(model, metrics)
        
        print("✅ Training completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during training: {str(e)}")
        raise e
