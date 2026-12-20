"""Canonical Week 6 service entry point.

The historical candidate adapter is preserved separately for replay and its
validation helpers are shared by the Round 2/3 implementations. Application
clients call integrated_service(payload), not the private candidate adapters.
"""
from src.week6_service_v1 import (
    input_check, validate_output, load_json, _unique_object, POLICY_PATH,
    configurations, run_candidate,
)

INTEGRATION_VERSION = "1.0"

def integrated_service(payload):
    """Return the guarded, structured application response and safe metadata.

    Payload: exactly {"question": str, "context_id": str}.
    Approved context is resolved inside the application; raw model output is
    never returned. This module can be imported without a notebook.
    """
    from src.week6_guarded_service import integrated_service as guarded
    return guarded(payload)
