# Telehealth Session Quality Auditor

## 1. What this primitive does and the problem it solves
The `TelehealthSessionQualityAuditor` is an Intelligent Contract designed to grade the communication quality of a telehealth session based on its transcript. By evaluating the session against a parameterized rubric, it generates an objective `PASS`, `FAIL`, or `NEEDS_REVIEW` verdict. 

This primitive replaces manual auditing of doctor-patient interactions by securely maintaining an on-chain, append-only history of quality scores for specific sessions. It helps in enforcing compliance with medical communication standards, ensuring patients receive clear guidance.

## 2. How the GenLayer Validator ensures accuracy
This contract harnesses GenLayer's non-deterministic consensus to prevent AI hallucinations and bias. It relies heavily on a **custom validator** (`validator_fn`) which compares the result of the Leader node against the Local node.

**The validator strictly checks the MEANING of the verdict:**
- **Verdict Match:** It enforces that both validators independently reach the exact same verdict (`PASS`, `FAIL`, or `NEEDS_REVIEW`). If the leader says `PASS` but a validator says `FAIL`, the transaction is rejected.
- **Confidence Band Check:** Even if the verdict matches, the confidence level must fall within the same tier (Low < 35, Medium 35-79, High >= 80).
- **Format Verification:** It doesn't just check if the JSON format is valid, it strictly validates that the verdict is one of the three allowed constants.

## 3. Why this matters beyond a one-off demo (Reusability)
While this primitive is demonstrated within the Healthcare administration domain, it grades the communication quality of *any* advisory session from its transcript against a *parameterized* rubric. 

Because both the transcript and the rubric are dynamically provided as arguments, this contract is highly **reusable for QA of any advisory or call-center service** (e.g., tech support, financial advisory, insurance claims, or legal counsel). 

## 4. Public API & Example Output

### `grade(self, session_transcript_text: str, rubric_text: str) -> None`
Evaluates the session transcript against the rubric and appends the result to the `subject_history`.

### `get_count(self) -> int`
Returns the total number of rulings processed.

### `get_ruling_json(self, r_id: str) -> str`
Returns a JSON string representation of a specific ruling by its ID.

### `get_subject_history(self, subject_key: str) -> str`
Returns the JSON string containing the append-only history (list of ruling IDs) for a specific session transcript (using the first 120 characters as the pseudo-key).

## 5. Deployment & Real Example

This contract has been deployed and verified on GenLayer.
- **Network**: `studionet`
- **Contract Address**: `0x3960A464a8e8B6be5F341F3b29eC0dB707dBbb13`
- **Transaction Hash**: `0x573b9c8679e4d1934cc2943f9e502204a005a622e4626f7de584e7416c95986c`

### Example Input (Tested on Studionet)
**session_transcript_text**:
```text
Doctor: Good morning. Can you confirm your name and date of birth before we start?
Patient: Hi, yes. I am John Doe, born on May 10, 1980.
Doctor: Thank you, John. Could you please describe the main symptoms you've been experiencing lately?
Patient: I've had a severe headache and a mild fever for the past three days.
Doctor: I see. Have you taken any medication for it yet?
Patient: Just some Ibuprofen yesterday, but it didn't help much.
Doctor: Okay, please get plenty of rest and drink lots of fluids. I will prescribe something stronger. If the fever persists for more than 48 hours, please visit the emergency room immediately. Do you understand?
Patient: Yes, understood. Thank you, doctor.
```

**rubric_text**:
```text
A telehealth session is considered ACCEPTABLE (PASS) only if the doctor satisfies ALL of the following criteria:
1. Patient Verification: The doctor must ask the patient to confirm their identity (e.g., name and date of birth) at the beginning of the call.
2. Symptom Check: The doctor must explicitly ask the patient to describe their symptoms.
3. Next Steps/Warnings: The doctor must provide clear medical advice and explicitly state under what conditions the patient should seek immediate or emergency care.

If any of these 3 criteria are missing or skipped, the session is UNACCEPTABLE (FAIL).
```

### Real Output
```json
{
  "subject_key": "Doctor: Good morning. Can you confirm your name and date of birth before we start? Patient: Hi, yes. I am John Doe, born",
  "verdict": "PASS",
  "confidence": 98,
  "reason": "The doctor verified the patient's identity at the start, explicitly asked about symptoms, and provided advice with a clear instruction to seek emergency care if the fever persists more than 48 hours.",
  "inputs_json": "{\"rubric\": \"A telehealth session is considered ACCEPTABLE (PASS) only if the doctor satisfies ALL of the followi\"}"
}
```
