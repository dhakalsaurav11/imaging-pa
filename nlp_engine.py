"""
Imaging Intelligence Module - NLP Engine (Unstructured Data)
============================================================
Purpose:
    Parses unstructured clinical text to extract key evidence required for Prior Authorization.
    Focuses on "Conservative Therapy" duration, a common reason for soft denials.

Logic:
    - Normalizes text to lowercase.
    - Scans for modalities: "Physical Therapy", "Chiropractic", "NSAIDs".
    - Uses Regular Expressions (Regex) to extract numerical duration (weeks/months).
    - Compares findings against Payer Rules (Default: 6 weeks).

Usage:
    result = extract_conservative_therapy(clinical_note_text)
    if result['found']: ...

Author: Saurav Dhakal
Version: 1.0.0-alpha
"""
import re

def extract_conservative_therapy(text):
    """
    Scans a clinical note for evidence of Conservative Therapy duration.
    Target Payer Rule: "Must have tried PT/Chiro for at least 6 weeks."
    """
    evidence = {
        "found": False,
        "modality": None,
        "duration_weeks": 0,
        "snippet": ""
    }

    # 1. Normalize Text (Lower case for easier matching)
    text_lower = text.lower()

    # 2. Define Keywords for Modalities (PT, Chiro, NSAIDs)
    modalities = {
        "physical therapy": ["physical therapy", "pt ", "physio"],
        "chiropractic": ["chiropractic", "chiro", "manipulation"],
        "medication": ["nsaid", "ibuprofen", "naproxen", "medication"]
    }

    # 3. Search for Modalities
    for key, patterns in modalities.items():
        if any(pat in text_lower for pat in patterns):
            evidence["modality"] = key
            break # Stop at the first one found for this demo

    if not evidence["modality"]:
        return evidence # No therapy found at all

    # 4. Extract Duration (The "Intelligence" Part)
    # Regex Explanation:
    # (\d+)      -> Capture a number (e.g., "6")
    # \s* -> Allow whitespace
    # (week|wk)  -> Look for "week" or "wk"
    duration_pattern = re.search(r'(\d+)\s*(week|wk|month|mo)', text_lower)

    if duration_pattern:
        number = int(duration_pattern.group(1))
        unit = duration_pattern.group(2)
        
        # Convert months to weeks if necessary
        if "mo" in unit: 
            number = number * 4
            
        evidence["duration_weeks"] = number
        evidence["snippet"] = duration_pattern.group(0) # Capture the text "6 weeks"
        
        # 5. Apply the Payer Rule (Threshold: 6 Weeks)
        if number >= 6:
            evidence["found"] = True

    return evidence