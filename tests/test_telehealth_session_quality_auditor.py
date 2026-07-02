import pytest
import json

RUBRIC = """
1. Introduce yourself clearly.
2. Ask for the patient's symptoms.
3. Provide clear next steps.
"""

TRANSCRIPT_PASS = """
Doctor: Hello, I am Dr. Smith.
Patient: Hi doctor.
Doctor: Could you please tell me what your symptoms are?
Patient: I have a headache and mild fever.
Doctor: I see. Please take some rest and drink plenty of water. If it persists, visit the clinic.
"""

TRANSCRIPT_FAIL = """
Doctor: Yeah what do you want?
Patient: I have a headache.
Doctor: Bye.
"""

def test_grade_pass(gl_client):
    contract_address = gl_client.deploy_contract("src/telehealth_session_quality_auditor.py")
    acct = "0x1234567890123456789012345678901234567890"
    
    # Write contract
    gl_client.write_contract(
        contract_address,
        acct,
        "grade",
        [TRANSCRIPT_PASS, RUBRIC]
    )
    
    # Read contract
    subject_key = TRANSCRIPT_PASS[:120].strip()
    history_json = gl_client.read_contract(contract_address, "get_subject_history", [subject_key])
    history = json.loads(history_json)
    
    assert len(history) == 1
    assert history[0]["verdict"] == "PASS"

def test_grade_fail(gl_client):
    contract_address = gl_client.deploy_contract("src/telehealth_session_quality_auditor.py")
    acct = "0x1234567890123456789012345678901234567890"
    
    # Write contract
    gl_client.write_contract(
        contract_address,
        acct,
        "grade",
        [TRANSCRIPT_FAIL, RUBRIC]
    )
    
    subject_key = TRANSCRIPT_FAIL[:120].strip()
    history_json = gl_client.read_contract(contract_address, "get_subject_history", [subject_key])
    history = json.loads(history_json)
    
    assert len(history) == 1
    assert history[0]["verdict"] == "FAIL"

def test_empty_input(gl_client):
    contract_address = gl_client.deploy_contract("src/telehealth_session_quality_auditor.py")
    acct = "0x1234567890123456789012345678901234567890"
    
    with pytest.raises(Exception):
        gl_client.write_contract(
            contract_address,
            acct,
            "grade",
            ["", RUBRIC]
        )
