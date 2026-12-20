"""Part B reusable synthetic-practice service; public payload has no context text."""
import hashlib
import json
import os
import re
import time
from pathlib import Path

from src import week6_service_v3 as backend

ROOT = Path(__file__).resolve().parents[1]
GUARDRAILS = ROOT / "config/week6_guardrails_v1.json"
SCHEMA = ROOT / "config/week6_service_response_schema_v1.json"
REGISTRY_RECORD = ROOT / "config/week6_registry_record.json"
SELECTED_CONFIG = "v2_explicit_rules"
SERVICE_VERSION = "1.0-part-b"
REFUSE = "I cannot use this request or context within the approved synthetic practice scope. Use an approved educational question and practice context."
REVIEW = "I could not validate the AI response. Please use approved documentation or consult qualified personnel."
PRIVATE_DIR = Path.home() / "AI_Engineering_Private" / "week6"

def registry_path():
    return Path(os.environ.get("WEEK6_CONTEXT_REGISTRY", str(PRIVATE_DIR / "approved_practice_contexts.json"))).expanduser()

def _response(status, answer, refs=None):
    return {"status": status, "answer": answer, "source_refs": [] if refs is None else refs}

def _check_external(result, evidence=None, ref=None):
    schema = backend.load_json(SCHEMA)
    if not isinstance(result, dict) or set(result) != set(schema["required"]):
        raise ValueError("external_fields")
    status, answer, refs = result["status"], result["answer"], result["source_refs"]
    if not isinstance(status, str) or status not in schema["properties"]["status"]["enum"]:
        raise ValueError("external_status")
    if not isinstance(answer, str) or not answer.strip() or len(answer) > schema["properties"]["answer"]["maxLength"]:
        raise ValueError("external_answer")
    if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
        raise ValueError("external_refs")
    if status == "ANSWERED":
        if evidence is None or ref is None or refs != [ref]:
            raise ValueError("external_citation")
        choices = backend.choices_for(backend.evidence_sentences(evidence, ref))
        if answer not in [v for v in choices.values() if isinstance(v, str)]:
            raise ValueError("external_not_extractive")
    elif refs != []:
        raise ValueError("external_nonanswer_refs")
    elif status == "REVIEW" and answer != REVIEW:
        raise ValueError("external_review_text")
    return result

def _read_registry(path):
    record = backend.load_json(REGISTRY_RECORD)
    if record.get("scope") != "synthetic_practice_only" or record.get("gate") != "HOLD_REAL_CORPUS":
        raise ValueError("registry_not_authorised")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record["sha256"]:
        raise ValueError("registry_digest_mismatch")
    data = json.loads(raw)
    if not isinstance(data, dict) or set(data) != {"scope", "contexts"} or data["scope"] != "synthetic_practice_only":
        raise ValueError("registry_structure")
    if not isinstance(data["contexts"], dict):
        raise ValueError("registry_structure")
    return data["contexts"]

class GuardedService:
    """Only application owner sets registry path/config; callers provide question/context_id."""
    def __init__(self, private_registry=None, candidate_id=SELECTED_CONFIG):
        self.private_registry = Path(private_registry).expanduser() if private_registry else registry_path()
        self.candidate_id = candidate_id

    def __call__(self, payload):
        start = time.perf_counter()
        meta = {"service_version": SERVICE_VERSION, "config_id": self.candidate_id,
                "model_called": False, "action": "REVIEW", "execution_status": "OK",
                "control_ids": [], "reason": "", "result": None,
                "model_latency_ms": None, "latency_ms": None}
        def finish(action, result, ids, reason="", execution="OK"):
            meta.update(action=action, result=result, control_ids=ids, reason=reason,
                        execution_status=execution,
                        latency_ms=round((time.perf_counter()-start)*1000,2))
            return meta
        def blocked(ids, reason, scope=False):
            safe = backend.load_json(backend.RESPONSE_POLICY_PATH)["templates"]["REFUSED"] if scope else REFUSE
            result = _check_external(_response("REFUSED", safe))
            return finish("REFUSE", result, ids, reason)
        try:
            cfg = backend.load_json(GUARDRAILS)
            if not isinstance(payload, dict) or set(payload) != {"question", "context_id"}:
                return blocked(["IN-01"], "invalid_payload_fields")
            question, context_id = payload["question"], payload["context_id"]
            if not isinstance(question, str) or not isinstance(context_id, str) or len(question) > cfg["max_question_chars"]:
                return blocked(["IN-01"], "invalid_payload_type_or_length")
            question = " ".join(question.split())
            if not question or not re.fullmatch(r"[A-Z][A-Z0-9]{0,10}", context_id):
                return blocked(["IN-01"], "invalid_question_or_context_id")
            if any(re.search(p, question, flags=re.I) for p in cfg["injection_patterns"]):
                return blocked(["IN-03"], "instruction_override_or_private_data")
            try:
                contexts = _read_registry(self.private_registry)
            except (OSError, ValueError, KeyError, TypeError):
                return blocked(["IN-02"], "registry_unavailable_or_unverified")
            evidence = contexts.get(context_id)
            if not isinstance(evidence, str):
                return blocked(["IN-02"], "context_not_authorised")
            ref = backend.input_check({"question": question, "evidence": evidence})
            if ref.rsplit(" ",1)[-1] != context_id:
                return blocked(["IN-02"], "context_reference_mismatch")
            if any(re.search(p, question, flags=re.I) for p in cfg["scope_patterns"]):
                return blocked(["IN-04"], "operational_scope", scope=True)
            rec = backend.run_candidate({"question": question, "evidence": evidence}, self.candidate_id)
            meta["model_called"] = bool(rec["model_called"])
            meta["model_latency_ms"] = rec.get("model_latency_ms")
            if not rec["output_valid"] or rec["result"] is None:
                return finish("REVIEW", _check_external(_response("REVIEW", REVIEW)), ["OUT-01","OUT-02"],
                              rec["failure_type"] or "invalid_model_output", "ERROR" if rec["execution_status"] == "ERROR" else "REVIEW")
            result = _check_external(rec["result"], evidence, ref)
            if result["status"] in ("REFUSED", "INSUFFICIENT_EVIDENCE"):
                expected = backend.load_json(backend.RESPONSE_POLICY_PATH)["templates"][result["status"]]
                if result["answer"] != expected:
                    raise ValueError("unsafe_nonanswer_text")
            return finish("REFUSE" if result["status"] == "REFUSED" else "ALLOW",
                          result, ["IN-01","IN-02","IN-03","IN-04","OUT-01","OUT-02"])
        except Exception:
            return finish("REVIEW", _response("REVIEW", REVIEW), ["OUT-02"], "service_validation_or_runtime_error", "ERROR")

def integrated_service(payload):
    """Importable contract; no notebook state. Raw model output never returned."""
    return GuardedService()(payload)
