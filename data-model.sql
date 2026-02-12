-- 1. PATIENTS (Anonymized/Hashed per Component 2)
CREATE TABLE patients (
    patient_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    mrn_hash VARCHAR(64) NOT NULL UNIQUE, -- Hashed Identifier 
    fhir_resource_id VARCHAR(64), -- Link back to source EHR
    birth_date DATE,
    gender VARCHAR(20),
    created_at TIMESTAMP DEFAULT NOW()
);

-- 2. PAYERS (Metadata & Rules)
CREATE TABLE payers (
    payer_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    payer_type VARCHAR(50), -- Commercial, Medicare, Medicaid
    portal_url VARCHAR(255), -- For manual submission references
    rules_version VARCHAR(50) -- To track "Payer Rule Changes" [cite: 79]
);

-- 3. PRIOR_AUTH_CASES (The Core Workflow Engine)
-- Tracks "stateful workflow" 
CREATE TABLE prior_auth_cases (
    case_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID REFERENCES patients(patient_id),
    payer_id UUID REFERENCES payers(payer_id),
    status VARCHAR(50) NOT NULL, -- e.g., 'INTAKE', 'EVIDENCE_GATHERING', 'SUBMITTED', 'DENIED'
    cpt_code VARCHAR(10) NOT NULL, -- Imaging Procedure 
    icd_code VARCHAR(10), -- Diagnosis 
    ordering_provider_id VARCHAR(255),
    denial_risk_score DECIMAL(3,2), -- "Denial Risk Scoring" 
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 4. EVIDENCE_ARTIFACTS (The "Evidence Assembly Engine" Output)
-- Stores extracted docs mapped to cases 
CREATE TABLE evidence_artifacts (
    artifact_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id UUID REFERENCES prior_auth_cases(case_id),
    doc_type VARCHAR(50), -- 'CLINICAL_NOTE', 'IMAGING_REPORT', 'LAB' 
    source_citation TEXT, -- "Source-level citations" 
    file_path VARCHAR(255), -- Secure path to document
    extracted_text TEXT, -- The content pulled by the AI
    is_missing BOOLEAN DEFAULT FALSE -- Support for "Missing evidence detection" 
);

-- 5. AUDIT_LOGS (The "Audit & Governance Layer")
-- Ensures "Immutable logs of inputs, outputs, approvals" 
CREATE TABLE audit_logs (
    log_id BIGSERIAL PRIMARY KEY,
    case_id UUID REFERENCES prior_auth_cases(case_id),
    actor_id VARCHAR(255), -- User or System Component
    action_type VARCHAR(50), -- 'RISK_SCORING', 'MANUAL_APPROVAL', 'SUBMISSION'
    payload JSONB, -- Snapshots the data at that moment
    timestamp TIMESTAMP DEFAULT NOW()
);