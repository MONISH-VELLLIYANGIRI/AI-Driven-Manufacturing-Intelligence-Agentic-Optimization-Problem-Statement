import unittest
import threading
import time
import json
import urllib.request
import urllib.error
import uvicorn
from backend.app import app

PORT = 8011
BASE_URL = f"http://127.0.0.1:{PORT}"

class TestManufacturingAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Start FastAPI app in a background thread using Uvicorn
        cls.server_thread = threading.Thread(
            target=uvicorn.run,
            args=(app,),
            kwargs={"host": "127.0.0.1", "port": PORT, "log_level": "error"},
            daemon=True
        )
        cls.server_thread.start()
        
        # Give the server a moment to start and train models
        time.sleep(3.0)

    def request_json(self, url, method="GET", data=None):
        req = urllib.request.Request(url, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/json")
            json_data = json.dumps(data).encode("utf-8")
            req.data = json_data
        
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                body = response.read().decode("utf-8")
                return response.status, json.loads(body)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8")
            return e.code, json.loads(body)

    def test_01_static_homepage(self):
        # Test serving index.html
        req = urllib.request.Request(f"{BASE_URL}/")
        with urllib.request.urlopen(req) as response:
            self.assertEqual(response.status, 200)
            body = response.read().decode("utf-8")
            self.assertIn("AI-Driven Manufacturing Intelligence Dashboard", body)

    def test_02_get_batches(self):
        status, data = self.request_json(f"{BASE_URL}/api/batches")
        self.assertEqual(status, 200)
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 60)
        # Check first item keys
        first = data[0]
        self.assertIn("Batch_ID", first)
        self.assertIn("Status", first)
        self.assertIn("Hardness", first)

    def test_03_get_batch_details(self):
        status, data = self.request_json(f"{BASE_URL}/api/batches/T001")
        self.assertEqual(status, 200)
        self.assertEqual(data["Batch_ID"], "T001")
        self.assertIn("time_series", data)
        self.assertIn("anomalies", data)
        self.assertIsInstance(data["time_series"], list)
        self.assertTrue(len(data["time_series"]) > 0)

    def test_04_predict_endpoint(self):
        payload = {
            "Granulation_Time": 15.0,
            "Binder_Amount": 8.5,
            "Drying_Temp": 60.0,
            "Drying_Time": 25.0,
            "Compression_Force": 12.0,
            "Machine_Speed": 160.0,
            "Lubricant_Conc": 1.1
        }
        status, data = self.request_json(f"{BASE_URL}/api/predict", method="POST", data=payload)
        self.assertEqual(status, 200)
        self.assertIn("Hardness", data)
        self.assertIn("Quality_Score", data)
        self.assertIn("Yield_Score", data)
        self.assertIn("Performance_Score", data)
        self.assertIn("Energy_Score", data)
        
        # Verify scores are bounded between 0 and 100
        self.assertTrue(0 <= data["Quality_Score"] <= 100)

    def test_05_optimize_endpoint(self):
        payload = {
            "Quality": 30.0,
            "Yield": 30.0,
            "Performance": 20.0,
            "Energy": 20.0
        }
        status, data = self.request_json(f"{BASE_URL}/api/optimize", method="POST", data=payload)
        self.assertEqual(status, 200)
        self.assertIn("parameters", data)
        self.assertIn("predictions", data)
        self.assertIn("Granulation_Time", data["parameters"])
        self.assertIn("Quality_Score", data["predictions"])

    def test_06_anomalies_endpoint(self):
        status, data = self.request_json(f"{BASE_URL}/api/anomalies")
        self.assertEqual(status, 200)
        self.assertIn("total_anomalous_batches", data)
        self.assertIn("total_anomalies_count", data)
        self.assertIn("anomalous_batches", data)

    def test_07_golden_signature_endpoints(self):
        # 1. Get current golden signature
        status, data = self.request_json(f"{BASE_URL}/api/golden-signature")
        self.assertEqual(status, 200)
        self.assertIn("Machine_Speed", data)
        
        # Save old speed to verify update
        old_speed = data["Machine_Speed"]
        
        # 2. Update/Approve new golden signature
        new_sig = data.copy()
        new_speed = 175.0 if old_speed != 175.0 else 180.0
        new_sig["Machine_Speed"] = new_speed
        
        status, res = self.request_json(f"{BASE_URL}/api/golden-signature/approve", method="POST", data=new_sig)
        self.assertEqual(status, 200)
        self.assertEqual(res["status"], "Success")
        
        # 3. Retrieve again and verify
        status, updated_data = self.request_json(f"{BASE_URL}/api/golden-signature")
        self.assertEqual(status, 200)
        self.assertEqual(updated_data["Machine_Speed"], new_speed)

    def test_08_copilot_chat(self):
        payload = {"prompt": "What is the average energy consumption of our batches?"}
        status, data = self.request_json(f"{BASE_URL}/api/copilot/chat", method="POST", data=payload)
        self.assertEqual(status, 200)
        self.assertIn("ai_response", data)
        self.assertIn("audio_base64", data)
        self.assertTrue(len(data["ai_response"]) > 0)

    def test_09_copilot_voice(self):
        import wave
        import os
        import requests
        
        # Create a valid 1.5-second silent wav file (12000 samples at 8kHz)
        wav_path = "test_query.wav"
        with wave.open(wav_path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(1)
            w.setframerate(8000)
            w.writeframes(b'\x80' * 12000)
            
        try:
            url = f"{BASE_URL}/api/copilot/voice"
            with open(wav_path, "rb") as f:
                files = {"file": ("test_query.wav", f, "audio/wav")}
                res = requests.post(url, files=files, timeout=25)
                
            # If the server is offline or fails for another reason, we verify API response structure
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertIn("ai_response", data)
            self.assertIn("audio_base64", data)
        finally:
            if os.path.exists(wav_path):
                os.remove(wav_path)

if __name__ == "__main__":
    unittest.main()
