"""
Model evaluation script for SageMaker Processing
Evaluates trained model performance
"""
import json
import pathlib
import pickle
import tarfile
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    mean_squared_error,
    mean_absolute_error,
    r2_score
)

def extract_model(model_path):
    """
    Extract the model from tar.gz file
    """
    with tarfile.open(model_path) as tar:
        tar.extractall(path=".")
    
    # Load the model
    model = joblib.load("model.pkl")
    return model

def evaluate_model(model, test_data):
    """
    Evaluate the model on test data
    """
    print("🔄 Evaluating model performance...")
    
    # Separate features and target
    target_column = test_data.columns[-1]
    feature_columns = test_data.columns[:-1]
    
    X_test = test_data[feature_columns]
    y_test = test_data[target_column]
    
    print(f"Test data shape: {X_test.shape}")
    print(f"Target distribution: {y_test.value_counts() if len(y_test.unique()) <= 10 else 'Continuous values'}")
    
    # Make predictions
    y_pred = model.predict(X_test)
    
    # Determine problem type
    unique_values = len(y_test.unique())
    is_classification = unique_values <= 10
    
    if is_classification:
        print("📊 Classification Metrics:")
        
        accuracy = accuracy_score(y_test, y_pred)
        print(f"Accuracy: {accuracy:.4f}")
        
        # Classification report
        class_report = classification_report(y_test, y_pred, output_dict=True)
        print("Classification Report:")
        print(classification_report(y_test, y_pred))
        
        # Confusion Matrix
        cm = confusion_matrix(y_test, y_pred)
        print("Confusion Matrix:")
        print(cm)
        
        metrics = {
            "accuracy": accuracy,
            "classification_report": class_report,
            "confusion_matrix": cm.tolist(),
            "problem_type": "classification",
            "model_type": type(model).__name__
        }
        
        # For pipeline conditional logic (using accuracy as main metric)
        metrics["mse"] = 1 - accuracy  # Convert to error-like metric for condition
        
    else:
        print("📊 Regression Metrics:")
        
        mse = mean_squared_error(y_test, y_pred)
        rmse = np.sqrt(mse)
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        print(f"MSE: {mse:.4f}")
        print(f"RMSE: {rmse:.4f}")
        print(f"MAE: {mae:.4f}")
        print(f"R²: {r2:.4f}")
        
        metrics = {
            "mse": mse,
            "rmse": rmse,
            "mae": mae,
            "r2_score": r2,
            "problem_type": "regression",
            "model_type": type(model).__name__
        }
    
    # Additional stats
    metrics.update({
        "test_samples": len(y_test),
        "feature_count": len(feature_columns),
        "prediction_mean": float(np.mean(y_pred)),
        "prediction_std": float(np.std(y_pred)),
        "target_mean": float(np.mean(y_test)),
        "target_std": float(np.std(y_test))
    })
    
    return metrics

def save_evaluation_report(metrics):
    """
    Save evaluation metrics to file
    """
    output_dir = "/opt/ml/processing/evaluation"
    pathlib.Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Convert numpy types to native Python types for JSON serialization
    json_metrics = {}
    for key, value in metrics.items():
        if isinstance(value, np.integer):
            json_metrics[key] = int(value)
        elif isinstance(value, np.floating):
            json_metrics[key] = float(value)
        elif isinstance(value, np.ndarray):
            json_metrics[key] = value.tolist()
        else:
            json_metrics[key] = value
    
    # Save main evaluation report
    evaluation_path = f"{output_dir}/evaluation.json"
    with open(evaluation_path, "w") as f:
        json.dump(json_metrics, f, indent=2)
    
    print(f"✅ Evaluation report saved to {evaluation_path}")
    
    # Create a summary report
    if json_metrics["problem_type"] == "classification":
        summary = {
            "model_quality": "GOOD" if json_metrics["accuracy"] >= 0.8 else "NEEDS_IMPROVEMENT",
            "main_metric": "accuracy",
            "main_metric_value": json_metrics["accuracy"],
            "recommendation": "APPROVE" if json_metrics["accuracy"] >= 0.8 else "REJECT"
        }
    else:
        # For regression, lower MSE is better
        summary = {
            "model_quality": "GOOD" if json_metrics["mse"] <= 10.0 else "NEEDS_IMPROVEMENT",
            "main_metric": "mse",
            "main_metric_value": json_metrics["mse"],
            "recommendation": "APPROVE" if json_metrics["mse"] <= 10.0 else "REJECT"
        }
    
    summary_path = f"{output_dir}/summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    
    print(f"✅ Summary report saved to {summary_path}")
    
    return evaluation_path

if __name__ == "__main__":
    print("🚀 Starting model evaluation...")
    
    try:
        # Load test data
        test_data = pd.read_csv("/opt/ml/processing/test/test.csv")
        print(f"Loaded test data: {test_data.shape}")
        
        # Extract and load model
        model_path = "/opt/ml/processing/model/model.tar.gz"
        model = extract_model(model_path)
        print(f"Loaded model: {type(model).__name__}")
        
        # Evaluate model
        metrics = evaluate_model(model, test_data)
        
        # Save evaluation report
        report_path = save_evaluation_report(metrics)
        
        print("✅ Model evaluation completed successfully!")
        print(f"📋 Report saved to: {report_path}")
        
    except Exception as e:
        print(f"❌ Error during evaluation: {str(e)}")
        raise e
