# Release Templates

These templates are the release-pack artifacts that close the `P0` release-governance and validation items in [Security Hardening Remediation Plan](../SECURITY_HARDENING_REMEDIATION_PLAN.md).

Use them together with:
- [Application Security and Release Checklist](../APPLICATION_SECURITY_AND_RELEASE_CHECKLIST.md)
- [Release Process](../RELEASE_PROCESS.md)
- [Release Evidence Bundle Spec](../release_governance/RELEASE_EVIDENCE_BUNDLE_SPEC.md)
- [Manual Signing Procedure](../release_governance/MANUAL_SIGNING_PROCEDURE.md)

## Template Set

| Template | Primary use |
|----------|-------------|
| [Release Notes Template](RELEASE_NOTES_TEMPLATE.md) | release summary, known limitations, exceptions, and signoff metadata |
| [Dependency Review Record Template](DEPENDENCY_REVIEW_RECORD_TEMPLATE.md) | direct dependency justification, review date, and release-specific package notes |
| [Vulnerability Disposition Template](VULNERABILITY_DISPOSITION_TEMPLATE.md) | disposition record for `pip-audit` findings and accepted exceptions |
| [Exception and Risk Acceptance Template](EXCEPTION_AND_RISK_ACCEPTANCE_TEMPLATE.md) | per-release exception and approval record tied to checklist IDs |
| [Release Validation Worksheet](RELEASE_VALIDATION_WORKSHEET.md) | minimum release validation suite |
| [Transaction Validation Matrix](TRANSACTION_VALIDATION_MATRIX.md) | `SM50`, `SM51`, `ST06`, and `DB02` coverage matrix |
| [Failure-Mode Validation Worksheet](FAILURE_MODE_VALIDATION_WORKSHEET.md) | environment and runtime failure-mode validation |
| [Client Handoff Checklist](CLIENT_HANDOFF_CHECKLIST.md) | approved artifact delivery and handoff evidence |
| [Operator Guide Template](OPERATOR_GUIDE_TEMPLATE.md) | end-user guidance for profiles, credentials, exports, deletion, and cleanup |
| [Support Responsibility Matrix Template](SUPPORT_RESPONSIBILITY_MATRIX_TEMPLATE.md) | named ownership for endpoint, SAP, logging, and user support |

## Expected Workflow

1. Create a release evidence bundle with `tools\release\new_release_evidence_bundle.ps1`.
2. Copy or generate the dependency evidence with the scripts in `tools\release\`.
3. Fill out the templates inside the bundle for the specific release.
4. Complete the signoff section in [Application Security and Release Checklist](../APPLICATION_SECURITY_AND_RELEASE_CHECKLIST.md).
