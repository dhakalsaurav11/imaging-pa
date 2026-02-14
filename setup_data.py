"""
Imaging Intelligence Utility - FHIR Data Seeder
===============================================
Purpose:
    Generates controlled test data in the public HAPI FHIR Sandbox.
    Crucial for simulating specific denial scenarios (e.g., Pacemaker contraindication)
    without relying on unstable public data.

Process:
    1. Creates a new 'Patient' resource.
    2. Adds a specific 'Condition' resource (ICD-10: Z95.0 - Cardiac Pacemaker).
    3. Links the Condition to the Patient.
    4. Outputs the new Patient ID for use in the main application.

Usage:
    Run once to generate a fresh test case:
    $ python setup_data.py

Author: Saurav Dhakal
Version: 1.0.0-alpha
Last Updated: 2026-02-12
"""
import requests
import json

FHIR_BASE_URL = "http://hapi.fhir.org/baseR4"

def create_demo_data():
    # 1. Create the Patient
    patient_resource = {
        "resourceType": "Patient",
        "name": [{"family": "Test", "given": ["Pacemaker"]}],
        "gender": "male",
        "birthDate": "1980-01-01"
    }
    
    print("Creating Patient...")
    p_response = requests.post(f"{FHIR_BASE_URL}/Patient", json=patient_resource)
    p_response.raise_for_status()
    patient_id = p_response.json()["id"]
    print(f"✅ Created Patient ID: {patient_id}")

    # 2. Add the 'Pacemaker' Condition (Z95.0)
    condition_resource = {
        "resourceType": "Condition",
        "clinicalStatus": {
            "coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]
        },
        "verificationStatus": {
            "coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed"}]
        },
        "code": {
            "coding": [
                {"system": "http://hl7.org/fhir/sid/icd-10", "code": "Z95.0", "display": "Presence of cardiac and vascular implants and grafts"}
            ]
        },
        "subject": {"reference": f"Patient/{patient_id}"}
    }

    print("Adding Pacemaker Condition...")
    c_response = requests.post(f"{FHIR_BASE_URL}/Condition", json=condition_resource)
    c_response.raise_for_status()
    print(f"✅ Added Condition: Z95.0 (Pacemaker)")
    
    print("\n------------------------------------------------")
    print(f"🎉 SUCCESS! UPDATE YOUR SCRIPT WITH THIS ID:")
    print(f"TEST_PATIENT_ID = \"{patient_id}\"")
    print("------------------------------------------------")

if __name__ == "__main__":
    create_demo_data()