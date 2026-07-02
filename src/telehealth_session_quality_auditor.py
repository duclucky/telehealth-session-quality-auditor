# v0.2.16
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *

import json
import typing
from dataclasses import dataclass

# PURPOSE: Grades the communication quality of a telehealth session from its 
# transcript against a parameterized rubric. Reusable for QA of any advisory or call-center service.

@allow_storage
@dataclass
class Ruling:
    subject_key: str
    verdict: str
    confidence: bigint
    reason: str
    inputs_json: str

class Contract(gl.Contract):
    rulings: TreeMap[str, Ruling]
    subject_history: TreeMap[str, str]
    next_id: bigint

    def __init__(self):
        self.next_id = bigint(0)

    @gl.public.write
    def grade(self, session_transcript_text: str, rubric_text: str) -> None:
        """
        Grades a telehealth session's transcript against a provided rubric.
        The result is agreed upon via GenLayer's nondeterministic consensus.
        """
        if not session_transcript_text or not session_transcript_text.strip():
            raise gl.vm.UserError("Session transcript is missing or too short to be evaluated.")
        if not rubric_text or not rubric_text.strip():
            raise gl.vm.UserError("Rubric text is missing or too short.")

        # Edge case: Max bounds for inputs (to protect VM memory)
        max_transcript_len = 8000
        if len(session_transcript_text) > max_transcript_len:
            session_transcript_text = session_transcript_text[:max_transcript_len] + "... [TRUNCATED]"

        subject_key = session_transcript_text[:120].strip()

        def leader_fn():
            prompt = f"""You are a strict QA auditor for telehealth communication sessions.
You must evaluate the following session transcript against the provided rubric.

RUBRIC:
{rubric_text}

SESSION TRANSCRIPT:
{session_transcript_text}

Evaluate the transcript strictly based on the rubric.
Determine the quality verdict. It MUST be exactly one of the following:
- PASS: The session meets the acceptable standards defined in the rubric.
- FAIL: The session clearly violates or fails to meet the core standards.
- NEEDS_REVIEW: The transcript is ambiguous, incomplete, or impossible to evaluate accurately.

Return a JSON object with exactly these three keys:
- "verdict": "PASS" | "FAIL" | "NEEDS_REVIEW"
- "confidence": an integer from 0 to 100
- "reason": a short explanation of why this verdict was reached
"""
            res = gl.nondet.exec_prompt(prompt, response_format="json")
            
            v_raw = str(res.get("verdict", "")).upper()
            if "PASS" in v_raw:
                verdict = "PASS"
            elif "FAIL" in v_raw:
                verdict = "FAIL"
            else:
                verdict = "NEEDS_REVIEW"
                
            conf = max(0, min(100, int(res.get("confidence", 0))))
            reason = str(res.get("reason", ""))[:400]
            
            return json.dumps({
                "verdict": verdict,
                "confidence": conf,
                "reason": reason
            }, sort_keys=True)

        def validator_fn(leader_res: typing.Any) -> bool:
            if not isinstance(leader_res, gl.vm.Return):
                return False
            try:
                leader = json.loads(leader_res.calldata)
            except Exception:
                return False
                
            mine = json.loads(leader_fn())
            
            # Check 1: Meaning match (exact verdict match)
            if leader.get("verdict") != mine.get("verdict"):
                return False

            # Check 2: Confidence band match
            def get_band(c: int) -> int:
                return 0 if c < 35 else (1 if c < 80 else 2)

            if get_band(leader.get("confidence", 0)) != get_band(mine.get("confidence", 0)):
                return False

            return True

        # Execute consensus
        raw = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)
        payload = json.loads(raw)
        
        inputs_dict = {"rubric": rubric_text[:100]}

        ruling = Ruling(
            subject_key=subject_key,
            verdict=payload["verdict"],
            confidence=bigint(payload["confidence"]),
            reason=payload["reason"],
            inputs_json=json.dumps(inputs_dict, sort_keys=True)
        )

        r_id = str(self.next_id)
        self.rulings[r_id] = ruling
        
        existing_history = self.subject_history.get(subject_key)
        if existing_history:
            try:
                h_list = json.loads(existing_history)
            except Exception:
                h_list = []
        else:
            h_list = []
            
        h_list.append(r_id)
        self.subject_history[subject_key] = json.dumps(h_list)
        
        self.next_id += 1

    @gl.public.view
    def get_count(self) -> int:
        return int(self.next_id)

    @gl.public.view
    def get_ruling_json(self, r_id: str) -> str:
        if r_id not in self.rulings:
            return "{}"
        r = self.rulings[r_id]
        return json.dumps({
            "subject_key": r.subject_key,
            "verdict": r.verdict,
            "confidence": int(r.confidence),
            "reason": r.reason,
            "inputs_json": r.inputs_json
        })

    @gl.public.view
    def get_subject_history(self, subject_key: str) -> str:
        return self.subject_history.get(subject_key) or "[]"
