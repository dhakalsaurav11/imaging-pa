"""
Imaging PA - Backend API
=========================================================================
Purpose:
    Serves as the central orchestration engine for the platform.
    - Hosts the FastAPI server.
    - Manages the "Nurse Queue" state (in-memory database).
    - Connects to the FHIR Sandbox for live clinical data.
    - Coordinates the NLP Engine and PDF Generator.

Key Components:
    - @app.get("/api/queue"): Runs the Denial Risk Rules and returns the current worklist.
    - @app.post("/api/case/{id}/act"): Handles workflow transitions (e.g., Send to Provider).
    - @app.get("/api/case/{id}/download"): Triggers the PDF Packet generation.

Author: Saurav Dhakal
Version: 1.0.0-alpha
Last Updated: 2026-02-12
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse #
from pydantic import BaseModel
from datetime import datetime
import requests
import io

# Import custom modules
from nlp_engine import extract_conservative_therapy
from pdf_generator import generate_pa_packet

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 1. DATA MODELS & STORAGE ---
class ActionRequest(BaseModel):
    action_type: str
    note: str

# Mock Database
CASE_DB = {
    "CASE-LIVE-001": {
        "status": "NEEDS_REVIEW",
        "history": []
    }
}

# --- 2. CONFIGURATION & MOCK DATA ---
FHIR_BASE_URL = "http://hapi.fhir.org/baseR4"
TEST_PATIENT_ID = "131267835"

MOCK_CLINICAL_NOTE = """
Patient Assessment: 45yo male presents with chronic lower back pain.
Pain rating 7/10. Patient has completed 8 weeks of physical therapy 
and home exercises with minimal relief.
Requesting MRI to rule out herniation.
"""

# --- 3. CORE LOGIC ---
def analyze_case(patient_id):
    case_report = {"risks": [], "evidence": []}

    # A. STRUCTURED CHECK (Pacemaker Logic)
    try:
        url = f"{FHIR_BASE_URL}/Condition?patient={patient_id}"
        response = requests.get(url, timeout=5)
        data = response.json()
        if 'entry' in data:
            for entry in data['entry']:
                resource = entry['resource']
                if 'code' in resource and 'coding' in resource['code']:
                    for coding in resource['code']['coding']:
                        if coding.get('code') == "Z95.0":
                            case_report["risks"].append("CRITICAL: Pacemaker Detected (Z95.0)")
    except Exception as e:
        print(f"FHIR Error: {e}")

    # B. UNSTRUCTURED CHECK (NLP Logic)
    nlp_result = extract_conservative_therapy(MOCK_CLINICAL_NOTE)
    
    if nlp_result["found"]:
        case_report["evidence"].append(f"✅ SUCCESS: Found {nlp_result['duration_weeks']} weeks of {nlp_result['modality']}.")
    else:
        case_report["risks"].append(f"MISSING EVIDENCE: Conservative therapy < 6 weeks (Found: {nlp_result['duration_weeks']})")

    return case_report

# --- 4. API ENDPOINTS ---
@app.get("/api/queue")
def get_queue():
    analysis = analyze_case(TEST_PATIENT_ID)
    
    if "CASE-LIVE-001" not in CASE_DB:
        CASE_DB["CASE-LIVE-001"] = {"status": "NEEDS_REVIEW", "history": []}
        
    db_record = CASE_DB["CASE-LIVE-001"]
    current_status = db_record["status"]
    
    # Visual Logic
    status = current_status
    if current_status == "NEEDS_REVIEW":
        if any("CRITICAL" in r for r in analysis["risks"]):
            risk_score = "CRITICAL"
            risk_reason = analysis["risks"][0]
        elif analysis["risks"]:
            status = "MISSING_INFO"
            risk_score = "MEDIUM"
            risk_reason = analysis["risks"][0]
        else:
            status = "READY"
            risk_score = "LOW"
            risk_reason = "Ready for Submission"
    else:
        status = current_status
        risk_score = "LOW"
        risk_reason = f"Action Logged: {current_status}"

    return [{
        "id": "CASE-LIVE-001",
        "patient": "Test, Pacemaker (ID: 131267835)",
        "procedure": "MRI Lumbar Spine (72148)",
        "status": status,
        "riskScore": risk_score,
        "riskReason": risk_reason,
        "submitted": "Just Now"
    }]

@app.get("/api/case/{case_id}")
def get_case_details(case_id: str):
    nlp_result = extract_conservative_therapy(MOCK_CLINICAL_NOTE)
    
    draft_message = ""
    if not nlp_result["found"]:
        draft_message = (
            f"Dr. Smith,\n\nRe: Patient {TEST_PATIENT_ID}\n"
            f"Current documentation notes '{nlp_result.get('snippet', 'unspecified duration')}' of therapy. "
            f"Payer policy requires 6 weeks. Please clarify."
        )

    return {
        "case_id": case_id,
        "full_note": MOCK_CLINICAL_NOTE.strip(),
        "highlight_snippet": nlp_result.get("snippet", ""),
        "nlp_found": nlp_result["found"],
        "draft_message": draft_message
    }

@app.post("/api/case/{case_id}/act")
def perform_action(case_id: str, request: ActionRequest):
    if case_id not in CASE_DB:
        CASE_DB[case_id] = {"status": "NEEDS_REVIEW", "history": []}
    
    if request.action_type == "SEND_TO_PROVIDER":
        CASE_DB[case_id]["status"] = "WAITING_PROVIDER"
    elif request.action_type == "SUBMIT_TO_PAYER":
        CASE_DB[case_id]["status"] = "SUBMITTED"

    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "action": request.action_type,
        "content": request.note,
        "user": "Nurse_User_1"
    }
    CASE_DB[case_id]["history"].append(log_entry)
    return {"status": "success", "new_state": CASE_DB[case_id]["status"]}

# --- DOWNLOAD ENDPOINT ---
@app.get("/api/case/{case_id}/download")
def download_packet(case_id: str):
    # 1. Gather Data
    nlp_result = extract_conservative_therapy(MOCK_CLINICAL_NOTE)
    
    patient_data = {
        "name": "Test, Pacemaker",
        "id": TEST_PATIENT_ID,
        "dob": "1980-01-01"
    }
    
    evidence_data = {
        "found": nlp_result["found"],
        "duration": nlp_result.get("duration_weeks", 0),
        "snippet": nlp_result.get("snippet", "No text found")
    }

    # 2. Generate PDF
    pdf_buffer = generate_pa_packet(patient_data, MOCK_CLINICAL_NOTE, evidence_data)

    # 3. Return as File Download
    return StreamingResponse(
        pdf_buffer, 
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=PA_Packet_{case_id}.pdf"}
    )

@app.get("/")
def serve_dashboard():
    with open("dashboard.html", "r") as f:
        return HTMLResponse(content=f.read())