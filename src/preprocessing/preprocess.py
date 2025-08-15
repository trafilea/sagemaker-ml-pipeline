"""
Data preprocessing script for SageMaker Processing
Handles feature engineering and data splitting
"""
import argparse
import os
import warnings
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
import joblib

warnings.filterwarnings("ignore")

def preprocess_data(base_dir):
    """
    Preprocess the input data and split into train/validation/test sets
    """
    # Read the data
    df = pd.read_csv(os.path.join(base_dir, "dataset.csv"))
    
    print(f"Dataset shape: {df.shape}")
    print(f"Dataset columns: {df.columns.tolist()}")
    
    # Basic data cleaning
    df = df.dropna()
    
    # Separate features and target
    # Assuming last column is the target
    target_column = df.columns[-1]
    feature_columns = df.columns[:-1]
    
    X = df[feature_columns]
    y = df[target_column]
    
    print(f"Features: {len(feature_columns)} columns")
    print(f"Target: {target_column}")
    
    # Identify numeric and categorical columns
    numeric_features = X.select_dtypes(include=[np.number]).columns.tolist()
    categorical_features = X.select_dtypes(exclude=[np.number]).columns.tolist()
    
    print(f"Numeric features: {numeric_features}")
    print(f"Categorical features: {categorical_features}")
    
    # Create preprocessing pipeline
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), numeric_features),
            ('cat', LabelEncoder(), categorical_features) if categorical_features else ('cat', 'passthrough', [])
        ]
    )
    
    # Handle categorical encoding properly
    if categorical_features:
        # For multiple categorical features, we need to handle them separately
        from sklearn.preprocessing import OneHotEncoder
        preprocessor = ColumnTransformer(
            transformers=[
                ('num', StandardScaler(), numeric_features),
                ('cat', OneHotEncoder(drop='first', sparse=False), categorical_features)
            ]
        )
    
    # Split the data
    X_temp, X_test, y_temp, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y if len(y.unique()) < 20 else None
    )
    
    X_train, X_val, y_train, y_val = train_test_split(
        X_temp, y_temp, test_size=0.25, random_state=42, stratify=y_temp if len(y_temp.unique()) < 20 else None
    )
    
    print(f"Train set: {X_train.shape}")
    print(f"Validation set: {X_val.shape}")
    print(f"Test set: {X_test.shape}")
    
    # Fit preprocessor on training data
    X_train_processed = preprocessor.fit_transform(X_train)
    X_val_processed = preprocessor.transform(X_val)
    X_test_processed = preprocessor.transform(X_test)
    
    # Create feature names for processed data
    if categorical_features:
        cat_feature_names = []
        try:
            # Get feature names from OneHotEncoder
            if hasattr(preprocessor.named_transformers_['cat'], 'get_feature_names_out'):
                cat_feature_names = preprocessor.named_transformers_['cat'].get_feature_names_out(categorical_features).tolist()
            else:
                cat_feature_names = [f"{col}_{val}" for col in categorical_features for val in range(preprocessor.named_transformers_['cat'].categories_[categorical_features.index(col)].shape[0])]
        except:
            cat_feature_names = [f"cat_feature_{i}" for i in range(X_train_processed.shape[1] - len(numeric_features))]
        
        feature_names = numeric_features + cat_feature_names
    else:
        feature_names = numeric_features
    
    # Convert back to DataFrames with proper column names
    X_train_df = pd.DataFrame(X_train_processed, columns=feature_names)
    X_val_df = pd.DataFrame(X_val_processed, columns=feature_names)
    X_test_df = pd.DataFrame(X_test_processed, columns=feature_names)
    
    # Add target column
    train_df = X_train_df.copy()
    train_df[target_column] = y_train.reset_index(drop=True)
    
    val_df = X_val_df.copy()
    val_df[target_column] = y_val.reset_index(drop=True)
    
    test_df = X_test_df.copy()
    test_df[target_column] = y_test.reset_index(drop=True)
    
    return train_df, val_df, test_df, preprocessor

def save_datasets(train_df, val_df, test_df, preprocessor):
    """
    Save the processed datasets and preprocessor
    """
    # Save datasets
    train_df.to_csv("/opt/ml/processing/train/train.csv", index=False)
    val_df.to_csv("/opt/ml/processing/validation/validation.csv", index=False)
    test_df.to_csv("/opt/ml/processing/test/test.csv", index=False)
    
    # Save preprocessor for later use
    joblib.dump(preprocessor, "/opt/ml/processing/train/preprocessor.pkl")
    
    # Save feature information
    feature_info = {
        'feature_names': train_df.columns[:-1].tolist(),
        'target_name': train_df.columns[-1],
        'num_features': len(train_df.columns) - 1
    }
    
    import json
    with open("/opt/ml/processing/train/feature_info.json", "w") as f:
        json.dump(feature_info, f)
    
    print("✅ Datasets and preprocessor saved successfully!")
    print(f"Train: {train_df.shape}")
    print(f"Validation: {val_df.shape}")
    print(f"Test: {test_df.shape}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-data", type=str, required=True)
    args = parser.parse_args()
    
    print("🔄 Starting data preprocessing...")
    
    try:
        train_df, val_df, test_df, preprocessor = preprocess_data(args.input_data)
        save_datasets(train_df, val_df, test_df, preprocessor)
        print("✅ Preprocessing completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during preprocessing: {str(e)}")
        raise e
