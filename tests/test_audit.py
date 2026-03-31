import json

import pytest

import src.utils.audit as audit


def test_build_audit_context_normalizes_connection_fields() -> None:
    context = audit.build_audit_context(
        connection={
            "name": " PROD ",
            "sid": " PRD ",
            "server": " sap.example.local ",
            "uuid": " 1234 ",
        },
        sap_user=" demo ",
        audit_session_id=" session-1 ",
        operation_id=" op-1 ",
        transaction_code=" ST06 ",
    )

    payload = context.to_payload()

    assert payload["sap_user"] == "demo"
    assert payload["system_name"] == "PROD"
    assert payload["system_sid"] == "PRD"
    assert payload["system_host"] == "sap.example.local"
    assert payload["connection_id"] == "1234"
    assert payload["audit_session_id"] == "session-1"
    assert payload["operation_id"] == "op-1"
    assert payload["transaction_code"] == "ST06"


def test_audit_scope_merges_and_resets_context() -> None:
    assert audit.get_current_audit_context() == {}

    with audit.audit_scope(audit.AuditContext(system_name="PRD", transaction_code="SM50")):
        assert audit.get_current_audit_context()["system_name"] == "PRD"

        with audit.audit_scope(batch_name="Daily checks"):
            current = audit.get_current_audit_context()
            assert current["system_name"] == "PRD"
            assert current["batch_name"] == "Daily checks"

        assert "batch_name" not in audit.get_current_audit_context()

    assert audit.get_current_audit_context() == {}


def test_audit_event_inherits_nested_scope_context(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_info(message: str, payload_json: str) -> None:
        assert message == "AUDIT %s"
        captured["payload"] = json.loads(payload_json)

    monkeypatch.setattr(audit.logger, "info", fake_info)

    with audit.audit_scope(
        audit.AuditContext(
            sap_user="DDIC",
            system_name="GRS SBX",
            audit_session_id="session-1",
            operation_id="batch-1",
            batch_name="Morning",
            trigger_mode="scheduled",
        )
    ):
        audit.audit_event("export_created", "success", artifact_type="pdf_batch")

    payload = captured["payload"]
    assert payload["sap_user"] == "DDIC"
    assert payload["system_name"] == "GRS SBX"
    assert payload["audit_session_id"] == "session-1"
    assert payload["operation_id"] == "batch-1"
    assert payload["batch_name"] == "Morning"
    assert payload["trigger_mode"] == "scheduled"
    assert payload["artifact_type"] == "pdf_batch"
