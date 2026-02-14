"""
Imaging Intelligence Prototype - Ingestion & Risk Logic
=====================================================
Purpose:
    A standalone Proof-of-Concept (PoC) script demonstrating the core
    "Ingestion Layer" and "Denial Risk Scoring" logic.
    
    This script served as the architectural blueprint for the full FastAPI backend.

Key Functions:
    - Connects to HAPI FHIR R4 to fetch live clinical conditions.
    - Applies a hardcoded "Blue Cross NM" payer rule set.
    - Detects high-risk ICD-10 codes (e.g., Z95.0) and flags them as "High Denial Risk".

Usage:
    Useful for testing core logic in isolation without the web server overhead.
    $ python ingestion-script.py

Author: Saurav Dhakal
Version: 1.0.0-alpha
Last Updated: 2026-02-12
"""
import requests
import json
from datetime import datetime, timedelta

# --- CONFIGURATION ---
FHIR_BASE_URL = "http://hapi.fhir.org/baseR4"  # Public Sandbox
PAYER_RULE = {
    # (Pasting the JSON Rule from Part 1 here for the script to use)
    "payer_id": "blue_cross_nm",
    "contraindications": [
        {"rule_id": "CONTRA_001", "icd_10_code": "Z95.0", "description": "Presence of Cardiac Pacemaker"}
    ]
}

def get_patient_conditions(patient_id):
    """
    Queries the FHIR Sandbox for a patient's active conditions.
    """
    url = f"{FHIR_BASE_URL}/Condition?patient={patient_id}"
    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error fetching data: {e}")
        return None

def check_denial_risk(patient_id, rule):
    """
    The Core Phase 1 Logic: Scans patient history for Contraindications.
    """
    print(f"--- Analyzing Patient {patient_id} against Payer Rules ---")
    
    # 1. INGESTION: Fetch real clinical data from FHIR Server
    conditions_bundle = get_patient_conditions(patient_id)
    
    if not conditions_bundle or 'entry' not in conditions_bundle:
        print("No conditions found for this patient.")
        return

    # 2. RISK SCORING: Compare fetched data against the JSON Rule
    found_risks = []
    
    for entry in conditions_bundle['entry']:
        resource = entry['resource']
        
        # Extract ICD-10 Code from the FHIR Condition Resource
        # (FHIR structures are deeply nested; this grabs the code safely)
        if 'code' in resource and 'coding' in resource['code']:
            for coding in resource['code']['coding']:
                code = coding.get('code')
                system = coding.get('system', '')
                
                # Check against our Payer Rule "Blacklist"
                for contra in rule['contraindications']:
                    if code == contra['icd_10_code']:
                        found_risks.append({
                            "risk": contra['description'],
                            "code": code,
                            "source_id": resource['id'] # Audit trail link
                        })

    # 3. REPORTING
    if found_risks:
        print(f"⚠️ HIGH DENIAL RISK DETECTED")
        for risk in found_risks:
            print(f"   [!] Found: {risk['risk']} (ICD-10: {risk['code']})")
            print(f"   >>> Source Evidence: {FHIR_BASE_URL}/Condition/{risk['source_id']}")
    else:
        print("✅ No contraindications found. Proceeding to evidence assembly.")

# --- EXECUTION ---

# I have pre-identified a patient in the HAPI Sandbox with a Pacemaker (Z95.0) for this demo.
# In a real app, this ID comes from your user selecting a patient in the UI.
TEST_PATIENT_ID = "131267835"
check_denial_risk(TEST_PATIENT_ID, PAYER_RULE)