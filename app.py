import os, base64
from io import BytesIO
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import requests
from PIL import Image

# Load environment variables from .env file
load_dotenv()

# Directly using your API key for now (later put in .env for safety)
API_KEY = "4Ybx1dxFPV88wNgFXrWYOmQ2Eg0WSq5MGDNjwN8sCBLXrbQeNe"

# Plant.id Health Assessment API endpoint
PLANT_ID_URL = (
    "https://plant.id/api/v3/health_assessment"
    "?details=local_name,description,url,treatment,classification,common_names,cause"
)

# Example Kindwise API endpoint (change to actual one if different)
KINDWISE_URL = "https://admin.kindwise.com/api/v1/example"  # Replace with correct endpoint

# Create Flask app
app = Flask(__name__)
CORS(app)

@app.get("/health")
def health():
    """Simple route to check if the backend is running."""
    return {"status": "ok"}

@app.get("/get-data")
def get_data():
    """Fetches data from the Kindwise API."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    try:
        r = requests.get(KINDWISE_URL, headers=headers, timeout=30)
        r.raise_for_status()
        return jsonify(r.json())
    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 500

def file_to_base64(file_storage, target_max=1280):
    """
    Reads an uploaded image, shrinks it if too large,
    and returns a base64-encoded string without newlines.
    """
    img = Image.open(file_storage.stream).convert("RGB")
    # Resize if image is too big
    if max(img.size) > target_max:
        ratio = target_max / float(max(img.size))
        img = img.resize((int(img.width * ratio), int(img.height * ratio)))
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode("utf-8")

@app.post("/predict")
def predict():
    """Receives an image from frontend, sends to Plant.id API, and returns results."""
    if "image" not in request.files:
        return jsonify({"error": "No image provided. Send as form-data with key 'image'."}), 400

    if not API_KEY:
        return jsonify({"error": "Server missing API_KEY"}), 500

    # Get uploaded files
    files = request.files.getlist("image")
    if not files:
        return jsonify({"error": "No valid image files received."}), 400

    # Convert images to base64
    images_b64 = [file_to_base64(f) for f in files]

    payload = {"images": images_b64}
    headers = {"Api-Key": API_KEY}

    try:
        r = requests.post(PLANT_ID_URL, json=payload, headers=headers, timeout=60)
    except requests.RequestException as e:
        return jsonify({"error": f"Network error: {e}"}), 502

    if r.status_code not in (200, 201):
        return jsonify({"error": "Upstream error", "status_code": r.status_code, "detail": r.text}), 502

    data = r.json()

    # Extract main health info
    result = data.get("result", {})
    health_pred = result.get("is_healthy", {})
    suggestions = result.get("disease", {}).get("suggestions", []) or []

    diseases_clean = []
    for s in suggestions:
        details = s.get("details", {})
        treatment = details.get("treatment", {})
        diseases_clean.append({
            "name": s.get("name"),
            "probability": round(float(s.get("probability", 0.0)), 4),
            "local_name": details.get("local_name"),
            "description": details.get("description"),
            "url": details.get("url"),
            "treatment": {
                "biological": treatment.get("biological"),
                "chemical": treatment.get("chemical"),
                "prevention": treatment.get("prevention"),
            }
        })

    # Final response
    response = {
        "is_healthy": bool(health_pred.get("binary")),
        "healthy_probability": round(float(health_pred.get("probability", 0.0)), 4),
        "diseases": diseases_clean
    }
    return jsonify(response), 200

if __name__ == "__main__":
    # Run backend
    app.run(host="0.0.0.0", port=8000, debug=True)
