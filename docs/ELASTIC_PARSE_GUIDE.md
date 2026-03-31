# Elastic Parse Guide

This application writes a JSON audit payload into the Windows Event Log event data.

To make those fields searchable in Elastic, decode `winlog.event_data.param1` into a dedicated namespace such as `sap_audit`.

## Recommended Filebeat Processor

```yaml
processors:
  - decode_json_fields:
      fields: ["winlog.event_data.param1"]
      target: "sap_audit"
      overwrite_keys: false
      add_error_key: true
```

Why this shape:
- keeps ECS fields intact
- places custom audit data under `sap_audit.*`
- makes `operator_user`, `sap_user`, `system_name`, `audit_session_id`, and `operation_id` individually searchable

## Expected Searchable Fields

After decoding, the following fields should be present when applicable:
- `sap_audit.operator_user`
- `sap_audit.sap_user`
- `sap_audit.system_name`
- `sap_audit.system_sid`
- `sap_audit.system_host`
- `sap_audit.connection_id`
- `sap_audit.audit_session_id`
- `sap_audit.operation_id`
- `sap_audit.transaction_code`
- `sap_audit.batch_name`
- `sap_audit.artifact_type`
- `sap_audit.file_path`
- `sap_audit.trigger_mode`
- `sap_audit.result`

The native Windows operator user should also appear separately under `winlog.user.*` when the collector resolves the supplied SID.

## Verification Checklist

1. Confirm Event Viewer shows source `SAP Automation` and the operator in the native User field.
2. Confirm the EventData JSON includes `operator_user`, `sap_user`, system fields, and correlation IDs.
3. Confirm Elastic documents contain decoded `sap_audit.*` fields after the processor is applied.
4. Verify the following queries return the expected events:
   - `winlog.provider_name:"SAP Automation" and winlog.user.name:"<operator>"`
   - `sap_audit.action:"sap_connect_end" and sap_audit.audit_session_id:"<session-id>"`
   - `sap_audit.action:"sap_disconnect" and sap_audit.audit_session_id:"<session-id>"`
   - `sap_audit.sap_user:"DDIC"`
   - `sap_audit.system_name:"GRS SBX"`
   - `sap_audit.audit_session_id:"<session-id>"`
   - `sap_audit.operation_id:"<operation-id>"`
   - `sap_audit.action:"batch_end" and sap_audit.operation_id:"<operation-id>"`
5. Verify failed connect and export paths still carry operator and correlation fields.
