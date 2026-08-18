import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from backend.data_loader import load_data

# Global models dictionary
_models = {}
_feature_names = [
    'Granulation_Time', 'Binder_Amount', 'Drying_Temp', 'Drying_Time', 
    'Compression_Force', 'Machine_Speed', 'Lubricant_Conc'
]
_target_names = [
    'Hardness', 'Friability', 'Disintegration_Time', 'Dissolution_Rate', 
    'Content_Uniformity', 'Avg_Power_Consumption', 'Duration_Minutes', 'Avg_Vibration'
]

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

# Active golden signature (for human-in-the-loop updates)
# Initialized to the average of the top 10% highest-quality batches in the dataset
_active_golden_signature = {
    "Granulation_Time": 15.0,
    "Binder_Amount": 8.5,
    "Drying_Temp": 60.0,
    "Drying_Time": 25.0,
    "Compression_Force": 12.0,
    "Machine_Speed": 160.0,
    "Lubricant_Conc": 1.1,
    "Hardness": 92.5,
    "Friability": 0.72,
    "Disintegration_Time": 7.9,
    "Dissolution_Rate": 91.2,
    "Content_Uniformity": 98.5,
    "Duration_Minutes": 235.0,
    "Avg_Power_Consumption": 22.8,
    "Avg_Vibration": 2.95,
    "Quality_Score": 95.0,
    "Yield_Score": 54.3,
    "Performance_Score": 68.0,
    "Energy_Score": 40.0
}

def train_models():
    global _models
    prod_df, sum_df, merged_df = load_data()

    X = merged_df[_feature_names]
    
    # Train a separate model for each target to enable individual feature importance
    for target in _target_names:
        y = merged_df[target]
        algo = _hybrid_mapping.get(target, 'Random Forest')
        if algo == 'Gradient Boosting':
            model = GradientBoostingRegressor(n_estimators=50, random_state=42)
        else:
            model = RandomForestRegressor(n_estimators=50, random_state=42)
        model.fit(X, y)
        _models[target] = model

    # Initialize golden signature from best batches
    calculate_initial_golden_signature(merged_df)

def calculate_initial_golden_signature(merged_df):
    global _active_golden_signature
    # Evaluate Quality Score for all rows
    quality_scores = []
    for _, row in merged_df.iterrows():
        qs = calculate_quality_score(
            row['Hardness'], row['Friability'], row['Disintegration_Time'],
            row['Dissolution_Rate'], row['Content_Uniformity']
        )
        quality_scores.append(qs)
    
    merged_df["Quality_Score"] = quality_scores
    # Sort and take top 5 batches
    top_batches = merged_df.sort_values(by="Quality_Score", ascending=False).head(5)
    
    # Compute mean of features and targets for top batches
    sig = {}
    for col in _feature_names + _target_names + ["Quality_Score"]:
        sig[col] = float(top_batches[col].mean())
        
    # Calculate scores for golden signature
    sig["Yield_Score"] = float((sig["Machine_Speed"] / 280) * (sig["Quality_Score"] / 100) * 100)
    sig["Performance_Score"] = float(0.5 * (100 - (sig["Duration_Minutes"] - 190) / 100 * 100) + 
                                     0.5 * (100 - (sig["Avg_Vibration"] - 2.5) / 1.2 * 100))
    sig["Energy_Score"] = float((sig["Avg_Power_Consumption"] - 20) / 7 * 100)
    
    _active_golden_signature = sig

def get_active_golden_signature():
    return _active_golden_signature

def set_active_golden_signature(new_sig):
    global _active_golden_signature
    _active_golden_signature = new_sig

def calculate_quality_score(hardness, friability, disintegration_time, dissolution_rate, content_uniformity):
    # Perfect targets: Hardness=95, Friability=0, Disintegration=8, Dissolution=100, Content Uniformity=100
    h_penalty = abs(hardness - 95.0) / 15.0 * 20.0
    f_penalty = friability * 15.0
    cu_penalty = abs(content_uniformity - 100.0) / 5.0 * 20.0
    d_penalty = (100.0 - dissolution_rate) / 15.0 * 15.0
    di_penalty = max(0.0, disintegration_time - 12.0) / 3.0 * 10.0
    
    score = 100.0 - (h_penalty + f_penalty + cu_penalty + d_penalty + di_penalty)
    return max(0.0, min(100.0, score))

def predict_outputs(inputs: dict) -> dict:
    """Predict outputs for a single set of controllable inputs."""
    # Convert inputs to pandas dataframe
    X_pred = pd.DataFrame([inputs])
    X_pred = X_pred[_feature_names]
    
    preds = {}
    for target, model in _models.items():
        preds[target] = float(model.predict(X_pred)[0])
        
    # Calculate derived scores
    qs = calculate_quality_score(
        preds['Hardness'], preds['Friability'], preds['Disintegration_Time'],
        preds['Dissolution_Rate'], preds['Content_Uniformity']
    )
    preds['Quality_Score'] = qs
    
    # Yield Score: speed (100-280) * Quality
    preds['Yield_Score'] = (inputs['Machine_Speed'] / 280.0) * (qs / 100.0) * 100.0
    
    # Performance Score: duration (190-280) and vibration (2.5-3.5)
    dur_score = 100.0 - (preds['Duration_Minutes'] - 190.0) / 90.0 * 100.0
    vib_score = 100.0 - (preds['Avg_Vibration'] - 2.5) / 1.0 * 100.0
    preds['Performance_Score'] = max(0.0, min(100.0, 0.5 * dur_score + 0.5 * vib_score))
    
    # Energy Score: power (20-27)
    preds['Energy_Score'] = max(0.0, min(100.0, (preds['Avg_Power_Consumption'] - 20.0) / 7.0 * 100.0))
    
    return preds

def get_feature_importances() -> dict:
    importances = {}
    algorithms = {}
    for target, model in _models.items():
        importances[target] = list(model.feature_importances_)
        algorithms[target] = _hybrid_mapping.get(target, 'Random Forest')
    return {
        "features": _feature_names,
        "importances": importances,
        "algorithms": algorithms
    }

def optimize_process(weights: dict) -> dict:
    """Find Pareto-optimal settings using a fast Randomized Search on the model predictions."""
    w_q = weights.get("Quality", 0.25)
    w_y = weights.get("Yield", 0.25)
    w_p = weights.get("Performance", 0.25)
    w_e = weights.get("Energy", 0.25)
    
    # Generate 5,000 random points within parameter ranges
    np.random.seed(42)
    N = 5000
    
    # Parameter Bounds
    rand_gran_time = np.random.choice([10, 12, 15, 18, 20, 22, 25, 27, 30], size=N)
    rand_binder = np.random.uniform(5.0, 15.0, size=N)
    rand_dry_temp = np.random.choice([45, 50, 55, 60, 65, 70, 73], size=N)
    rand_dry_time = np.random.choice(list(range(15, 50)), size=N)
    rand_comp_force = np.random.uniform(5.0, 18.0, size=N)
    rand_mach_speed = np.random.choice(list(range(100, 281, 10)), size=N)
    rand_lub_conc = np.random.uniform(0.5, 2.8, size=N)
    
    candidates = pd.DataFrame({
        'Granulation_Time': rand_gran_time,
        'Binder_Amount': rand_binder,
        'Drying_Temp': rand_dry_temp,
        'Drying_Time': rand_dry_time,
        'Compression_Force': rand_comp_force,
        'Machine_Speed': rand_mach_speed,
        'Lubricant_Conc': rand_lub_conc
    })
    
    # Predict all targets for these candidates
    # To run fast, we stack candidate predictions using the models
    preds = {}
    for target, model in _models.items():
        preds[target] = model.predict(candidates)
        
    # Vectorized quality scores
    h_pen = np.abs(preds['Hardness'] - 95.0) / 15.0 * 20.0
    f_pen = preds['Friability'] * 15.0
    cu_pen = np.abs(preds['Content_Uniformity'] - 100.0) / 5.0 * 20.0
    d_pen = (100.0 - preds['Dissolution_Rate']) / 15.0 * 15.0
    di_pen = np.maximum(0.0, preds['Disintegration_Time'] - 12.0) / 3.0 * 10.0
    
    q_scores = 100.0 - (h_pen + f_pen + cu_pen + d_pen + di_pen)
    q_scores = np.clip(q_scores, 0.0, 100.0)
    
    # Vectorized derived scores
    y_scores = (candidates['Machine_Speed'] / 280.0) * (q_scores / 100.0) * 100.0
    
    dur_score = 100.0 - (preds['Duration_Minutes'] - 190.0) / 90.0 * 100.0
    vib_score = 100.0 - (preds['Avg_Vibration'] - 2.5) / 1.0 * 100.0
    p_scores = np.clip(0.5 * dur_score + 0.5 * vib_score, 0.0, 100.0)
    
    e_scores = np.clip((preds['Avg_Power_Consumption'] - 20.0) / 7.0 * 100.0, 0.0, 100.0)
    
    # Overall score (maximizing quality, yield, performance, and MINIMIZING energy)
    overall_scores = (
        w_q * q_scores + 
        w_y * y_scores + 
        w_p * p_scores + 
        w_e * (100.0 - e_scores)
    )
    
    best_idx = np.argmax(overall_scores)
    
    best_params = candidates.iloc[best_idx].to_dict()
    
    # Clean types for json response
    best_params_clean = {k: float(v) if isinstance(v, (float, np.float64, np.float32)) else int(v) for k, v in best_params.items()}
    
    # Predict outputs for the best parameter candidate
    optimized_predictions = predict_outputs(best_params_clean)
    
    return {
        "parameters": best_params_clean,
        "predictions": optimized_predictions
    }
