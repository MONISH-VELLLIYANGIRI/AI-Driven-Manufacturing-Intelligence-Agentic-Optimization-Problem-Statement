import os
import requests
import base64
import tempfile
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv

# Load env variables
env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".env"))
load_dotenv(env_path)

# Import our backend logic
from backend.data_loader import load_data, get_batches_list, get_batch_time_series
from backend.models import (
    train_models, predict_outputs, optimize_process, 
    get_feature_importances, get_active_golden_signature, set_active_golden_signature
)
from backend.anomalies import scan_all_batches_for_anomalies, detect_batch_anomalies

app = FastAPI(title="AI-Driven Manufacturing Intelligence API")

# Enable CORS for local testing if needed
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup event: pre-load data and train models
@app.on_event("startup")
def startup_event():
    print("Pre-loading data and training hybrid models...")
    load_data()
    train_models()
    print("System initialization completed.")

# Pydantic models for request bodies
class PredictionRequest(BaseModel):
    Granulation_Time: float
    Binder_Amount: float
    Drying_Temp: float
    Drying_Time: float
    Compression_Force: float
    Machine_Speed: float
    Lubricant_Conc: float

class OptimizationRequest(BaseModel):
    Quality: float
    Yield: float
    Performance: float
    Energy: float

class GoldenSignatureApprovalRequest(BaseModel):
    Granulation_Time: float
    Binder_Amount: float
    Drying_Temp: float
    Drying_Time: float
    Compression_Force: float
    Machine_Speed: float
    Lubricant_Conc: float
    Hardness: float
    Friability: float
    Disintegration_Time: float
    Dissolution_Rate: float
    Content_Uniformity: float
    Duration_Minutes: float
    Avg_Power_Consumption: float
    Avg_Vibration: float
    Quality_Score: float
    Yield_Score: float
    Performance_Score: float
    Energy_Score: float

# REST Endpoints
@app.get("/api/batches")
def get_batches():
    try:
        return get_batches_list()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/batches/{batch_id}")
def get_batch_details(batch_id: str):
    # Ensure format e.g. T001
    bid = batch_id.upper()
    try:
        time_series = get_batch_time_series(bid)
        anomalies = detect_batch_anomalies(bid)
        return {
            "Batch_ID": bid,
            "time_series": time_series,
            "anomalies": anomalies
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} not found: {str(e)}")

@app.post("/api/predict")
def predict_batch(req: PredictionRequest):
    try:
        return predict_outputs(req.dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/optimize")
def optimize_batch(req: OptimizationRequest):
    try:
        weights = req.dict()
        # Ensure weights sum to 1.0
        total_w = sum(weights.values())
        if total_w == 0:
            weights = {k: 0.25 for k in weights}
        else:
            weights = {k: v / total_w for k, v in weights.items()}
        return optimize_process(weights)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/anomalies")
def get_all_anomalies():
    try:
        return scan_all_batches_for_anomalies()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/golden-signature")
def get_golden_signature():
    return get_active_golden_signature()

@app.post("/api/golden-signature/approve")
def approve_golden_signature(req: GoldenSignatureApprovalRequest):
    try:
        set_active_golden_signature(req.dict())
        return {"status": "Success", "message": "Golden Signature updated successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/feature-importances")
def get_importances():
    return get_feature_importances()

class ChatRequest(BaseModel):
    prompt: str

def get_manufacturing_context_prompt() -> str:
    # 1. Production summary
    batches = get_batches_list()
    total_batches = len(batches)
    oos_batches = len([b for b in batches if b["Status"] == "Out-of-Spec"])
    
    # 2. Energy & Carbon Footprint
    if total_batches > 0:
        avg_energy = sum(b["Avg_Power_Consumption"] for b in batches) / total_batches
    else:
        avg_energy = 0.0
    avg_carbon = avg_energy * 0.5
    
    # 3. Active Golden Signature
    gs = get_active_golden_signature()
    
    # 4. Global anomalies/alerts
    anoms_summary = scan_all_batches_for_anomalies()
    total_anomalies = anoms_summary.get("total_anomalies_count", 0)
    anom_list = []
    for bid, anoms in anoms_summary.get("anomalous_batches", {}).items():
        for anom in anoms:
            anom_list.append(f"Batch {bid}: {anom['type']} during {anom.get('phase', 'unknown')} phase - {anom['message']}")
    
    anoms_text = "\n".join(anom_list[:10])  # Limit to top 10 anomalies for length
    if len(anom_list) > 10:
        anoms_text += f"\n... and {len(anom_list) - 10} more alarms."

    context = f"""You are the Aegis AI Manufacturing Assistant, an expert copilot for a tablet manufacturing facility.
You have access to the current dashboard state:
- Total production batches in current run: {total_batches}
- Out-of-Spec batches (failing quality constraints): {oos_batches}
- Average Power Consumption: {avg_energy:.2f} kW
- Average Carbon Footprint: {avg_carbon:.2f} kg CO2e / batch
- Active Golden Signature Recipe & Target Settings:
  * Controllable parameters: Granulation Time = {gs.get('Granulation_Time', 0):.1f} min, Binder Amount = {gs.get('Binder_Amount', 0):.2f} %, Drying Temp = {gs.get('Drying_Temp', 0):.1f} C, Drying Time = {gs.get('Drying_Time', 0):.1f} min, Compression Force = {gs.get('Compression_Force', 0):.2f} kN, Machine Speed = {gs.get('Machine_Speed', 0):.1f} RPM, Lubricant Conc = {gs.get('Lubricant_Conc', 0):.2f} %.
  * Target Outcomes: Quality Score = {gs.get('Quality_Score', 0):.1f}%, Yield Score = {gs.get('Yield_Score', 0):.1f}%, Performance Score = {gs.get('Performance_Score', 0):.1f}%, Energy Score = {gs.get('Energy_Score', 0):.1f}%.
  * Continuous values: Hardness = {gs.get('Hardness', 0):.1f} N, Friability = {gs.get('Friability', 0):.2f}%, Disintegration Time = {gs.get('Disintegration_Time', 0):.1f} min, Dissolution Rate = {gs.get('Dissolution_Rate', 0):.1f}%, Avg Power = {gs.get('Avg_Power_Consumption', 0):.1f} kW, Duration = {gs.get('Duration_Minutes', 0):.1f} min, Avg Vibration = {gs.get('Avg_Vibration', 0):.2f} mm/s.
- Active Global Equipment & Process Alarms ({total_anomalies} total alerts):
{anoms_text if anoms_text else "No active alarms. All systems operating normally."}

Guidelines for your response:
1. Answer the user's questions clearly, concisely, and professionally.
2. Be direct and refer to specific data points. Keep answers under 3-4 sentences so they are suitable to be read aloud via voice synthesis (TTS).
3. If the user asks about anomalies or alarms, explain what is wrong and recommend actions (e.g. check bearings for vibration, raw material dampness for high humidity).
4. If they ask about recipes, highlight the parameters of the active golden signature.
5. Avoid markdown tables or long bullet lists since this response will be read aloud. Use simple text phrasing.
"""
    return context

def query_llm_and_tts(prompt: str) -> dict:
    base_url = os.getenv("NAVIGATE_BASE_URL", "https://apidev.navigatelabsai.com/v1")
    api_key = os.getenv("NAVIGATE_API_KEY", "")
    llm_model = os.getenv("NAVIGATE_LLM_MODEL", "gemini-2.5-flash")
    tts_model = os.getenv("NAVIGATE_TTS_MODEL", "gpt-4o-mini-tts")
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    # 1. Call Chat Completions
    system_prompt = get_manufacturing_context_prompt()
    chat_url = f"{base_url}/chat/completions"
    chat_data = {
        "model": llm_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
    }
    
    try:
        chat_res = requests.post(chat_url, headers=headers, json=chat_data, timeout=20)
        if chat_res.status_code != 200:
            raise HTTPException(status_code=500, detail=f"LLM API Error: {chat_res.text}")
        
        chat_json = chat_res.json()
        ai_text = chat_json["choices"][0]["message"]["content"]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to query LLM: {str(e)}")
        
    # 2. Call TTS to convert AI's response text to speech
    tts_url = f"{base_url}/audio/speech"
    tts_data = {
        "model": tts_model,
        "input": ai_text,
        "voice": "alloy"
    }
    
    audio_base64 = ""
    try:
        tts_res = requests.post(tts_url, headers=headers, json=tts_data, timeout=20)
        if tts_res.status_code == 200:
            audio_base64 = base64.b64encode(tts_res.content).decode("utf-8")
        else:
            print(f"TTS API Error: {tts_res.text}")
    except Exception as e:
        print(f"Failed to generate TTS: {str(e)}")
        
    return {
        "user_query": prompt,
        "ai_response": ai_text,
        "audio_base64": audio_base64
    }

@app.post("/api/copilot/chat")
def copilot_chat(req: ChatRequest):
    try:
        return query_llm_and_tts(req.prompt)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/copilot/voice")
async def copilot_voice(file: UploadFile = File(...)):
    base_url = os.getenv("NAVIGATE_BASE_URL", "https://apidev.navigatelabsai.com/v1")
    api_key = os.getenv("NAVIGATE_API_KEY", "")
    stt_model = os.getenv("NAVIGATE_STT_MODEL", "whisper-1")
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    # Save the uploaded file to a temporary file
    suffix = os.path.splitext(file.filename)[1] if file.filename else ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        content = await file.read()
        temp_file.write(content)
        temp_path = temp_file.name
        
    try:
        # Call Whisper transcription endpoint
        stt_url = f"{base_url}/audio/transcriptions"
        with open(temp_path, "rb") as f:
            files = {
                "file": (os.path.basename(temp_path), f, file.content_type or "audio/wav")
            }
            data = {
                "model": stt_model
            }
            stt_res = requests.post(stt_url, headers=headers, files=files, data=data, timeout=20)
            
        if stt_res.status_code != 200:
            raise HTTPException(status_code=500, detail=f"Whisper API Error: {stt_res.text}")
            
        stt_json = stt_res.json()
        user_text = stt_json.get("text", "")
        
        if not user_text.strip():
            return {
                "user_query": "[Silent/Inaudible]",
                "ai_response": "I'm sorry, I couldn't hear or understand that voice input. Please try speaking again or type your question.",
                "audio_base64": ""
            }
            
        res = query_llm_and_tts(user_text)
        return res
        
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

# Frontend routing
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))

@app.get("/")
def serve_index():
    path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(path):
        return FileResponse(
            path,
            headers={"Cache-Control": "no-store, no-cache, must-revalidate"}
        )
    raise HTTPException(status_code=404, detail="frontend/index.html not found.")

@app.get("/index.css")
def serve_css():
    path = os.path.join(FRONTEND_DIR, "index.css")
    if os.path.exists(path):
        return FileResponse(
            path, 
            media_type="text/css",
            headers={"Cache-Control": "no-store, no-cache, must-revalidate"}
        )
    raise HTTPException(status_code=404, detail="frontend/index.css not found.")

@app.get("/index.js")
def serve_js():
    path = os.path.join(FRONTEND_DIR, "index.js")
    if os.path.exists(path):
        return FileResponse(
            path, 
            media_type="application/javascript",
            headers={"Cache-Control": "no-store, no-cache, must-revalidate"}
        )
    raise HTTPException(status_code=404, detail="frontend/index.js not found.")
