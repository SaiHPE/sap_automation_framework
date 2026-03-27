# Release Validation Worksheet

Use this worksheet to close `VT-01` and `VAL-15`.

## Release Context

| Field | Value |
|-------|-------|
| Application Version | |
| Commit / Tag | |
| Validation Date | |
| Validator | |
| Target Environment | |
| Authentication Mode | |

## Minimum Validation Suite

| Validation item | Status | Evidence reference | Notes |
|-----------------|--------|--------------------|-------|
| Packaged EXE starts on target workstation without Python installed | | | |
| Packaged keyring smoke test returns `result=ok` | | | |
| Connection flow works in the intended authentication mode | | | |
| `%LOCALAPPDATA%\SAP Automation\` storage paths are used as expected | | | |
| No passwords appear in config, history, logs, or generated artifacts | | | |
| Windows Event Log auditing works when enabled | | | |
| Manual deletion from Files view works | | | |
| Manual deletion from History view works | | | |
| Retention cleanup completes successfully | | | |
| Release notes and exceptions are attached to the evidence bundle | | | |

## Conditional Validation

Only complete rows that are in scope for the release.

| Validation item | In scope | Status | Evidence reference | Notes |
|-----------------|----------|--------|--------------------|-------|
| Screenshot capture | | | | |
| PDF output | | | | |
| Batch execution | | | | |
| Scheduled execution | | | | |
| Keyring smoke-test EXE shared externally | | | | |

## Linked Worksheets

| Worksheet | Reference |
|-----------|-----------|
| Transaction validation matrix | |
| Failure-mode validation worksheet | |

## Validation Outcome

- Release validation passed: `yes / no`
- Open validation blockers:
