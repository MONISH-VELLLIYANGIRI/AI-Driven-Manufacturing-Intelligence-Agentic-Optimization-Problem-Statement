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

def run_comparison():
    print("Loading data...")
    prod_df, sum_df, merged_df = load_data()
    X = merged_df[feature_names]
    
    models = {
        "Linear Regression": LinearRegression(),
        "Decision Tree": DecisionTreeRegressor(random_state=42, max_depth=5),
        "Support Vector Regressor (SVR)": SVR(kernel='rbf', C=10.0, epsilon=0.1),
        "Random Forest (Current)": RandomForestRegressor(n_estimators=50, random_state=42),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=50, random_state=42)
    }
    
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    results = []
    
    print("Running cross-validation on 8 targets for each model...")
    for model_name, model in models.items():
        r2_scores = []
        mae_scores = []
        
        for target in target_names:
            y = merged_df[target]
            cv_results = cross_validate(
                model, X, y, cv=kf, 
                scoring=['r2', 'neg_mean_absolute_error'], 
                n_jobs=-1
            )
            
            r2_scores.append(np.mean(cv_results['test_r2']))
            # neg_mean_absolute_error is negative, so negate it to get positive MAE
            mae_scores.append(-np.mean(cv_results['test_neg_mean_absolute_error']))
            
        avg_r2 = np.mean(r2_scores)
        avg_mae = np.mean(mae_scores)
        
        # Calculate specifically for 'Hardness' (primary quality spec)
        y_hardness = merged_df['Hardness']
        cv_hardness = cross_validate(
            model, X, y_hardness, cv=kf, 
            scoring=['r2', 'neg_mean_absolute_error'], 
            n_jobs=-1
        )
        hardness_r2 = np.mean(cv_hardness['test_r2'])
        hardness_mae = -np.mean(cv_hardness['test_neg_mean_absolute_error'])
        
        results.append({
            "model": model_name,
            "avg_r2": avg_r2,
            "avg_mae": avg_mae,
            "hardness_r2": hardness_r2,
            "hardness_mae": hardness_mae
        })
        
    print("\nMODEL ACCURACY COMPARISON TABLE")
    print("| Model Architecture | Avg R² (All Targets) | Avg MAE (All Targets) | Hardness R² | Hardness MAE |")
    print("|:---|:---:|:---:|:---:|:---:|")
    for r in results:
        print(f"| {r['model']} | {r['avg_r2']:.4f} | {r['avg_mae']:.4f} | {r['hardness_r2']:.4f} | {r['hardness_mae']:.4f} |")

if __name__ == "__main__":
    run_comparison()
