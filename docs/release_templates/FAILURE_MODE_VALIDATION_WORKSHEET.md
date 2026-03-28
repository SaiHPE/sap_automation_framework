# Failure-Mode Validation Worksheet

Use this worksheet to close `VT-03` and checklist item `VAL-14`.

## Release Context

| Field | Value |
|-------|-------|
| Application Version | |
| Commit / Tag | |
| Validation Date | |
| Validator | |
| Target Environment | |

## Failure-Mode Scenarios

| Scenario | Expected operator-facing behavior | Status | Evidence reference | Notes |
|----------|----------------------------------|--------|--------------------|-------|
| SAP GUI scripting disabled on workstation | Clear failure path, no silent success, usable operator message | | | |
| SAP server-side scripting disabled | Clear failure path, no silent success, usable operator message | | | |
| Windows Credential Manager unavailable in `stored_password` strategy | Failure is surfaced and credential is not assumed to be stored | | | |
| Windows Event Log unavailable while auditing is enabled | Application continues with local behavior and logs the audit integration issue appropriately | | | |
| No logged-in SAP session for scheduled or batch execution | Run fails clearly and does not claim success | | | |
| `%LOCALAPPDATA%` write problem in managed storage path | Failure is visible and does not produce partial success claims | | | |

## Additional Release-Specific Failure Scenarios

| Scenario | Expected result | Status | Evidence reference | Notes |
|----------|-----------------|--------|--------------------|-------|
| | | | | |

## Validation Outcome

- Failure-mode validation passed: `yes / no`
- Additional action required before release:
