import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from backend.data_loader import load_data

# Features and Targets definition
_feature_names = [
    'Granulation_Time', 'Binder_Amount', 'Drying_Temp', 'Drying_Time', 
    'Compression_Force', 'Machine_Speed', 'Lubricant_Conc'
]
_target_names = [
    'Hardness', 'Friability', 'Disintegration_Time', 'Dissolution_Rate', 
    'Content_Uniformity', 'Avg_Power_Consumption', 'Duration_Minutes', 'Avg_Vibration'
]

# Map each target to its best performing model based on cross-validation
# (SVR is omitted since it was consistently outperformed by Random Forest and Gradient Boosting)
_hybrid_mapping = {
    'Hardness': 'Random Forest',
    'Friability': 'Gradient Boosting',
    'Disintegration_Time': 'Gradient Boosting',
    'Dissolution_Rate': 'Random Forest',
    'Content_Uniformity': 'Random Forest',
    'Avg_Power_Consumption': 'Random Forest',
    'Duration_Minutes': 'Random Forest',
    'Avg_Vibration': 'Gradient Boosting'
}

_models = {}

def train_hybrid_models():
    """Trains a separate, optimal model for each target variable based on the hybrid configuration."""
    global _models
    print("Loading data for hybrid model training...")
    prod_df, sum_df, merged_df = load_data()
    X = merged_df[_feature_names]
    
    print("\nTraining hybrid models:")
    for target in _target_names:
        algorithm = _hybrid_mapping[target]
        print(f" - Target '{target}': Training {algorithm}...")
        
        y = merged_df[target]
        
        if algorithm == 'Random Forest':
            model = RandomForestRegressor(n_estimators=50, random_state=42)
        elif algorithm == 'Gradient Boosting':
            model = GradientBoostingRegressor(n_estimators=50, random_state=42)
        else:
            # Fallback to Random Forest
            model = RandomForestRegressor(n_estimators=50, random_state=42)
            
        model.fit(X, y)
        _models[target] = model
    
    print("Hybrid model training complete.")

def predict_outputs(inputs: dict) -> dict:
    """Predict outputs using the trained hybrid models."""
    if not _models:
        raise ValueError("Models are not trained. Please run train_hybrid_models() first.")
        
    X_pred = pd.DataFrame([inputs])
    X_pred = X_pred[_feature_names]
    
    preds = {}
    for target, model in _models.items():
        preds[target] = float(model.predict(X_pred)[0])
        
    return preds

if __name__ == "__main__":
    # Test training and prediction
    train_hybrid_models()
    
    # Test prediction with active golden signature values
    sample_inputs = {
        "Granulation_Time": 15.0,
        "Binder_Amount": 8.5,
        "Drying_Temp": 60.0,
        "Drying_Time": 25.0,
        "Compression_Force": 12.0,
        "Machine_Speed": 160.0,
        "Lubricant_Conc": 1.1
    }
    
    print("\nTesting prediction on sample inputs:")
    predictions = predict_outputs(sample_inputs)
    for target, val in predictions.items():
        print(f" - {target}: {val:.4f} (Predicted by {_hybrid_mapping[target]})")
