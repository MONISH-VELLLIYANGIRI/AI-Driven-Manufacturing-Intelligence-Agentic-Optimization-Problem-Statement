import pandas as pd
import numpy as np
from backend.data_loader import load_data, get_batch_time_series

def detect_batch_anomalies(batch_id: str) -> list:
    """Analyze time-series data for a single batch and detect specific anomalies."""
    try:
        records = get_batch_time_series(batch_id)
    except Exception as e:
        return [{"type": "Error", "message": f"Could not load batch data: {str(e)}", "severity": "High"}]

    df = pd.DataFrame(records)
    if df.empty:
        return []

    anomalies = []

    # 1. Asset Reliability: High Vibration Alarm
    # Vibration > 5.0 mm/s indicates abnormal machine stress or alignment wear
    high_vib_points = df[df["Vibration_mm_s"] > 5.0]
    if not high_vib_points.empty:
        max_vib = float(df["Vibration_mm_s"].max())
        phases_affected = high_vib_points["Phase"].unique().tolist()
        anomalies.append({
            "type": "Asset Wear Alarm",
            "message": f"Abnormally high vibration peak of {max_vib:.2f} mm/s detected during phase(s): {', '.join(phases_affected)}. Recommend bearing check or re-alignment.",
            "severity": "High" if max_vib > 7.0 else "Medium",
            "phase": phases_affected[0]
        })

    # 2. Process Reliability: Power / Speed Mismatch (Mechanical Load/Friction)
    # If power consumption is high (> 40 kW) but motor speed is low (< 500 RPM) during active phases
    active_phases = ["Granulation", "Drying", "Milling", "Blending", "Compression", "Coating"]
    active_df = df[df["Phase"].isin(active_phases)]
    
    if not active_df.empty:
        mismatch = active_df[(active_df["Power_Consumption_kW"] > 35.0) & (active_df["Motor_Speed_RPM"] < 300.0)]
        if not mismatch.empty:
            anomalies.append({
                "type": "Mechanical Resistance Alarm",
                "message": "High power draw relative to low motor speed detected, indicating abnormal chamber friction or motor load. Recommend checking lubrication or filter blockages.",
                "severity": "High",
                "phase": mismatch["Phase"].iloc[0]
            })

    # 3. Environmental Quality: Damp Material / Drying Efficiency issues
    # During the Drying phase, if humidity stays high (> 2.8%) or power consumption remains high till the end
    drying_df = df[df["Phase"] == "Drying"]
    if not drying_df.empty:
        # Check final 20% of Drying phase
        cutoff = int(len(drying_df) * 0.8)
        drying_late = drying_df.iloc[cutoff:]
        avg_late_humidity = drying_late["Humidity_Percent"].mean()
        if avg_late_humidity > 2.8:
            anomalies.append({
                "type": "Material Dampness Warning",
                "message": f"Late-stage drying humidity is elevated at {avg_late_humidity:.2f}%. Raw material might have excessive dampness, or drying temperature was insufficient.",
                "severity": "Medium",
                "phase": "Drying"
            })

    # 4. Temperature Spikes
    # Temperature > 70 C is standard for drying, but outside drying, it shouldn't exceed 55 C
    nondrying_df = df[df["Phase"] != "Drying"]
    if not nondrying_df.empty:
        hot_points = nondrying_df[nondrying_df["Temperature_C"] > 55.0]
        if not hot_points.empty:
            max_temp = float(hot_points["Temperature_C"].max())
            anomalies.append({
                "type": "Thermal Overrun Warning",
                "message": f"Process temperature exceeded safety levels reaching {max_temp:.1f}°C outside drying phase. Check cooling systems.",
                "severity": "High",
                "phase": hot_points["Phase"].iloc[0]
            })

    return anomalies

def scan_all_batches_for_anomalies() -> dict:
    """Scan all 60 batches and return grouped anomalies summary."""
    prod_df, sum_df, merged_df = load_data()
    
    anomalous_batches = {}
    total_anomalies = 0
    
    for batch_id in merged_df["Batch_ID"]:
        batch_anoms = detect_batch_anomalies(batch_id)
        if batch_anoms:
            anomalous_batches[batch_id] = batch_anoms
            total_anomalies += len(batch_anoms)
            
    return {
        "total_anomalous_batches": len(anomalous_batches),
        "total_anomalies_count": total_anomalies,
        "anomalous_batches": anomalous_batches
    }
