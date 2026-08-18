import numpy as np
import pandas as pd
from sklearn.model_selection import KFold, cross_validate
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.svm import SVR
from backend.data_loader import load_data

# Features and Targets definition
feature_names = [
    'Granulation_Time', 'Binder_Amount', 'Drying_Temp', 'Drying_Time', 
    'Compression_Force', 'Machine_Speed', 'Lubricant_Conc'
]
target_names = [
    'Hardness', 'Friability', 'Disintegration_Time', 'Dissolution_Rate', 
    'Content_Uniformity', 'Avg_Power_Consumption', 'Duration_Minutes', 'Avg_Vibration'
]

def run_per_target_comparison():
    print("Loading data...")
    prod_df, sum_df, merged_df = load_data()
    X = merged_df[feature_names]
    
    models = {
        "Linear Regression": LinearRegression(),
        "Decision Tree": DecisionTreeRegressor(random_state=42, max_depth=5),
        "Support Vector Regressor (SVR)": SVR(kernel='rbf', C=10.0, epsilon=0.1),
        "Random Forest": RandomForestRegressor(n_estimators=50, random_state=42),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=50, random_state=42)
    }
    
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    
    # Store results: target -> model_name -> {r2, mae}
    target_results = {target: {} for target in target_names}
    
    print("Running cross-validation per target for all models...")
    for model_name, model in models.items():
        print(f"Evaluating {model_name}...")
        for target in target_names:
            y = merged_df[target]
            cv_results = cross_validate(
                model, X, y, cv=kf, 
                scoring=['r2', 'neg_mean_absolute_error'], 
                n_jobs=-1
            )
            
            avg_r2 = np.mean(cv_results['test_r2'])
            avg_mae = -np.mean(cv_results['test_neg_mean_absolute_error'])
            
            target_results[target][model_name] = {
                "r2": avg_r2,
                "mae": avg_mae
            }
            
    print("\n### DETAILED PER-TARGET PERFORMANCE COMPARISON")
    
    hybrid_config = {}
    
    for target in target_names:
        print(f"\n#### Target: {target}")
        print("| Model Architecture | R² Score | MAE |")
        print("|:---|:---:|:---:|")
        
        best_model_name = None
        best_r2 = -float('inf')
        
        for model_name in models.keys():
            res = target_results[target][model_name]
            r2 = res['r2']
            mae = res['mae']
            print(f"| {model_name} | {r2:.4f} | {mae:.4f} |")
            
            if r2 > best_r2:
                best_r2 = r2
                best_model_name = model_name
                
        hybrid_config[target] = (best_model_name, best_r2, target_results[target][best_model_name]['mae'])
        
    print("\n### RECOMMENDED HYBRID CONFIGURATION (BEST MODEL PER TARGET)")
    print("| Target Variable | Best Algorithm | R² Score | MAE |")
    print("|:---|:---|:---:|:---:|")
    for target, (best_model, r2, mae) in hybrid_config.items():
        print(f"| {target} | {best_model} | {r2:.4f} | {mae:.4f} |")

if __name__ == "__main__":
    run_per_target_comparison()
