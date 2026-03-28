# Application Security and Release Checklist

This checklist is the release-signoff and client-assurance control document for SAP Automation as currently implemented on March 26, 2026.

Use this checklist alongside:
- [Architecture](ARCHITECTURE.md)
- [Security and Data Handling](SECURITY_AND_DATA_HANDLING.md)
- [Release Process](RELEASE_PROCESS.md)
- [Current State and Limitations](CURRENT_STATE_AND_LIMITATIONS.md)
- [Security Hardening Remediation Plan](SECURITY_HARDENING_REMEDIATION_PLAN.md)

This document is intentionally focused on release readiness, client assurance, and deployment signoff. It should not be used as the engineering roadmap for future hardening work; open or partially implemented controls are tracked in [Security Hardening Remediation Plan](SECURITY_HARDENING_REMEDIATION_PLAN.md).

## 1. How to Use This Checklist

Status values describe the current maturity of each control, not whether a specific release has already been signed off.

| Status | Meaning |
|--------|---------|
| `implemented` | The control exists today. Release-specific evidence still needs to be collected and recorded. |
| `required-next-release` | The control is not fully in place and must be completed before the next client-facing release. |
| `planned` | The control is part of the longer-term hardening roadmap and is not the baseline gate for the next client-facing release. |
| `client-owned` | The control depends on the client environment or client-side operating model rather than this repository. |
| `risk-accepted` | The control is intentionally accepted as a known limitation for the release and must be recorded in the signoff section. |

Primary owners:
- `engineering`: product behavior, packaging, test assets, and repo-maintained release inputs
- `release-owner`: release execution, signoff evidence, release notes, and distribution
- `security/governance`: approval controls, signing governance, exception handling, and incident-response process
- `client`: endpoint, SAP, logging pipeline, and local operating environment controls

## 2. Scope and Positioning

| ID | Control | Status | Owner | Evidence |
|----|---------|--------|-------|----------|
| `SCP-01` | Product and client materials describe SAP Automation as a Windows desktop SAP monitoring automation tool. | `implemented` | `release-owner` | `docs/ARCHITECTURE.md`, `docs/CLIENT_PRESENTATION_DRAFT.md`, client-facing release notes or slide deck |
| `SCP-02` | Supported transaction scope is described as `SM50`, `SM51`, `ST06`, and `DB02` only. | `implemented` | `release-owner` | `docs/ARCHITECTURE.md`, `docs/CURRENT_STATE_AND_LIMITATIONS.md`, release notes |
| `SCP-03` | Release materials do not describe the application as a web app, email notification platform, or general-purpose SAP extraction tool. | `implemented` | `release-owner` | `docs/CURRENT_STATE_AND_LIMITATIONS.md`, `docs/CLIENT_PRESENTATION_DRAFT.md` |
| `SCP-04` | Release materials do not describe the application as `IRAP certified`. | `implemented` | `release-owner` | `docs/SECURITY_AND_DATA_HANDLING.md`, client-facing messaging review |
| `SCP-05` | Client wording uses `IRAP-aligned operating model` only in the limited sense documented in the security materials. | `implemented` | `release-owner` | `docs/SECURITY_AND_DATA_HANDLING.md`, release notes or slide deck |
| `SCP-06` | Client materials state that central log retention and SIEM controls remain client-environment responsibilities. | `implemented` | `release-owner` | `docs/SECURITY_AND_DATA_HANDLING.md`, client handoff pack |

## 3. Client Environment Preconditions

| ID | Control | Status | Owner | Evidence |
|----|---------|--------|-------|----------|
| `ENV-01` | Target endpoints are supported Windows workstations. | `client-owned` | `client` | Client deployment standard or workstation validation record |
| `ENV-02` | SAP GUI for Windows is installed on the target machine. | `client-owned` | `client` | Client deployment record or UAT environment checklist |
| `ENV-03` | The required SAP Logon entry exists on the target machine. | `client-owned` | `client` | UAT checklist or client workstation validation |
| `ENV-04` | SAP GUI scripting is enabled on the workstation. | `client-owned` | `client` | Client workstation configuration check |
| `ENV-05` | SAP server-side scripting is enabled for the target system, including `sapgui/user_scripting` where required. | `client-owned` | `client` | SAP basis confirmation or environment validation note |
| `ENV-06` | `%LOCALAPPDATA%` is writable for the operator account. | `client-owned` | `client` | Target machine validation |
| `ENV-07` | Windows Credential Manager is available if `stored_password` strategy will be used. | `client-owned` | `client` | `SAP_Automation_KeyringSmoke.exe` result or target machine validation |
| `ENV-08` | Windows Event Log writes are available if audit logging is expected. | `client-owned` | `client` | Windows Event Log validation on target machine |
| `ENV-09` | The client understands that scheduled execution depends on SAP GUI and a usable logged-in SAP session at runtime. | `implemented` | `release-owner` | `docs/CURRENT_STATE_AND_LIMITATIONS.md`, client handoff notes |

## 4. Credentials and Secret Handling

| ID | Control | Status | Owner | Evidence |
|----|---------|--------|-------|----------|
| `SEC-01` | The intended authentication strategy for the release is documented as `existing_session`, `prompt_password`, or `stored_password`. | `implemented` | `release-owner` | Release record, UAT scope, or client handoff notes |
| `SEC-02` | Persistent SAP passwords are stored only in Windows Credential Manager when `stored_password` strategy is used. | `implemented` | `engineering` | `src/core/credentials.py`, `docs/SECURITY_AND_DATA_HANDLING.md`, keyring smoke test |
| `SEC-03` | Passwords are not written to `profiles.json`, `batches.json`, `settings.json`, or `execution_history.json`. | `implemented` | `engineering` | `docs/SECURITY_AND_DATA_HANDLING.md`, release validation record |
| `SEC-04` | Passwords are not written to local debug logs. | `implemented` | `engineering` | `docs/SECURITY_AND_DATA_HANDLING.md`, release validation record |
| `SEC-05` | Passwords are not embedded in exported Excel, PDF, or screenshot artifacts. | `implemented` | `engineering` | `docs/SECURITY_AND_DATA_HANDLING.md`, release validation record |
| `SEC-06` | Profile deletion and auth-mode changes remove stored credentials when expected. | `implemented` | `engineering` | `docs/SECURITY_AND_DATA_HANDLING.md`, manual validation record, audit event sample |
| `SEC-07` | Build, signing, and distribution secrets are stored outside the repository and handled through an approved controlled process. | `required-next-release` | `security/governance` | Signed release procedure and access-control record |

## 5. Local Data Storage, Movement, and Retention

| ID | Control | Status | Owner | Evidence |
|----|---------|--------|-------|----------|
| `DAT-01` | Application-owned files write under `%LOCALAPPDATA%\SAP Automation\`. | `implemented` | `engineering` | `docs/ARCHITECTURE.md`, release validation record |
| `DAT-02` | Config files under `%LOCALAPPDATA%\SAP Automation\config\` contain non-secret metadata only. | `implemented` | `engineering` | `docs/SECURITY_AND_DATA_HANDLING.md`, release validation record |
| `DAT-03` | Export, history, log, and temp directories are confirmed in the expected managed locations for the release. | `implemented` | `release-owner` | Release validation checklist |
| `DAT-04` | Client materials state that report content stays local by default and is not automatically emailed, uploaded, synced, or transferred out by the application. | `implemented` | `release-owner` | `docs/SECURITY_AND_DATA_HANDLING.md`, client handoff pack |
| `DAT-05` | Client materials state that only audit metadata is expected to move centrally through the client's Windows logging pipeline. | `implemented` | `release-owner` | `docs/SECURITY_AND_DATA_HANDLING.md`, client handoff pack |
| `DAT-06` | Export, history, and debug-log retention values are confirmed for the specific release or client environment. | `implemented` | `release-owner` | Settings snapshot, release notes, or client configuration record |
| `DAT-07` | Manual deletion from the Files and History views is tested during release validation. | `implemented` | `engineering` | Manual validation record |
| `DAT-08` | Retention cleanup is tested during release validation. | `implemented` | `engineering` | Manual validation record or `retention_cleanup` audit event sample |

## 6. Audit Logging and Evidence

| ID | Control | Status | Owner | Evidence |
|----|---------|--------|-------|----------|
| `AUD-01` | Windows Event Log auditing is enabled for the release, or an explicit exception is recorded. | `implemented` | `release-owner` | Settings snapshot, release notes, or exception record |
| `AUD-02` | The event source appears as `SAP Automation` in the `Application` log when enabled. | `implemented` | `engineering` | Event Viewer screenshot or sample event export |
| `AUD-03` | Local support logs and Windows Event Log audit events are treated as separate streams. | `implemented` | `engineering` | `docs/SECURITY_AND_DATA_HANDLING.md`, release validation notes |
| `AUD-04` | Audit events have been observed for application start and stop. | `implemented` | `engineering` | Event Viewer screenshot or exported event sample |
| `AUD-05` | Audit events have been observed for SAP connect start and end. | `implemented` | `engineering` | Event Viewer screenshot or exported event sample |
| `AUD-06` | Audit events have been observed for profile changes and credential create/delete operations. | `implemented` | `engineering` | Event Viewer screenshot or exported event sample |
| `AUD-07` | Audit events have been observed for transaction runs, batch runs, artifact creation, deletion actions, settings changes, and retention cleanup. | `implemented` | `engineering` | Event Viewer screenshot or exported event sample |
| `AUD-08` | If central retention or search is required, the client's Windows Event Forwarding, Filebeat, or SIEM integration has been tested. | `client-owned` | `client` | Client SIEM validation record |
| `AUD-09` | Client materials state that the application audits automation actions, not every manual SAP GUI action performed after login. | `implemented` | `release-owner` | `docs/SECURITY_AND_DATA_HANDLING.md`, client handoff pack |

## 7. Dependency and Release Evidence Controls

| ID | Control | Status | Owner | Evidence |
|----|---------|--------|-------|----------|
| `SUP-01` | The direct runtime dependency set is reviewed and justified for the release. | `required-next-release` | `engineering` | Approved dependency manifest attached to release evidence bundle |
| `SUP-02` | The exact approved package set used for the release is captured and archived. | `required-next-release` | `release-owner` | Release dependency manifest from isolated build environment |
| `SUP-03` | An isolated vulnerability scan is run for the release and the result date is recorded. | `required-next-release` | `engineering` | Scan report attached to release evidence bundle |
| `SUP-04` | Critical or actively exploited dependency issues are fixed or explicitly dispositioned before release. | `required-next-release` | `security/governance` | Signed finding disposition or exception record |
| `SUP-05` | The breadth of `flet[all]` is explicitly accepted for the release or reduced after review. | `required-next-release` | `engineering` | Dependency review note in release evidence bundle |
| `SUP-06` | Release inputs are driven from a locked or equivalently controlled dependency source rather than open-ended live resolution. | `implemented` | `engineering` | `uv.lock` or equivalent locked release input artifact |
| `SUP-07` | A per-release SBOM is generated and archived. | `implemented` | `engineering` | SBOM file attached to release evidence bundle |
| `SUP-08` | External release automation dependencies are pinned to immutable references. | `planned` | `engineering` | Release workflow design or CI configuration review |
| `SUP-09` | An out-of-cycle rebuild path exists for malicious package publishes or critical vulnerability response. | `implemented` | `release-owner` | `docs/RELEASE_PROCESS.md` support lifecycle section |
| `SUP-10` | Release review explicitly considers current dependency advisories at build time rather than relying on quarterly review alone. | `required-next-release` | `release-owner` | Signed release evidence bundle with dependency review date |

## 8. Build, Packaging, and Signing Controls

| ID | Control | Status | Owner | Evidence |
|----|---------|--------|-------|----------|
| `REL-01` | The release is built from a reviewed commit or tag with recorded version and build date. | `required-next-release` | `release-owner` | Release notes, build metadata, or signed release record |
| `REL-02` | The standard packaging process in [Release Process](RELEASE_PROCESS.md) is followed. | `implemented` | `release-owner` | Build log from `tools/build_release.ps1` |
| `REL-03` | `dist\SAP_Automation.exe` is produced successfully. | `implemented` | `release-owner` | Build artifact listing |
| `REL-04` | `dist\SAP_Automation_KeyringSmoke.exe` is produced when environment validation or external sharing requires it. | `implemented` | `release-owner` | Build artifact listing |
| `REL-05` | The packaged keyring smoke test returns `result=ok`. | `implemented` | `release-owner` | Smoke-test console output or saved log |
| `REL-06` | `dist\SHA256SUMS.txt` is generated. | `implemented` | `release-owner` | `dist/SHA256SUMS.txt` |
| `REL-07` | Client-facing binaries are code signed before distribution. | `required-next-release` | `security/governance` | Signed artifact metadata and signing record |
| `REL-08` | Checksums are regenerated and archived after signing if the binaries change. | `required-next-release` | `release-owner` | Post-signing `SHA256SUMS.txt` |
| `REL-09` | Signed artifacts are stored in a controlled release location. | `required-next-release` | `release-owner` | Release storage record or artifact repository reference |
| `REL-10` | Release notes record the version, dependency review date, validation date, known limitations, and exceptions. | `required-next-release` | `release-owner` | Release notes package |
| `REL-11` | A release evidence bundle is assembled and archived. | `required-next-release` | `release-owner` | Release evidence bundle path or archive reference |

## 9. Functional and Security Validation

| ID | Control | Status | Owner | Evidence |
|----|---------|--------|-------|----------|
| `VAL-01` | The packaged EXE starts on a target workstation without Python installed. | `implemented` | `engineering` | Manual validation record |
| `VAL-02` | The connection flow works in the intended release authentication mode. | `implemented` | `engineering` | Manual validation record |
| `VAL-03` | `SM50`, `SM51`, `ST06`, and `DB02` run successfully in the target environment. | `implemented` | `engineering` | Manual validation record |
| `VAL-04` | Excel export behavior is verified in the target environment. | `implemented` | `engineering` | Manual validation record |
| `VAL-05` | Screenshot behavior is verified if enabled for the release. | `implemented` | `engineering` | Manual validation record |
| `VAL-06` | Optional PDF output is verified if enabled for the release. | `implemented` | `engineering` | Manual validation record |
| `VAL-07` | Batch execution is verified if the client will use batches. | `implemented` | `engineering` | Manual validation record |
| `VAL-08` | Scheduled execution is verified if the client will use schedules. | `implemented` | `engineering` | Manual validation record |
| `VAL-09` | The scheduler fallback behavior is reviewed and explicitly accepted for the target environment if schedules are in scope. | `implemented` | `release-owner` | `docs/CURRENT_STATE_AND_LIMITATIONS.md` plus release signoff note |
| `VAL-10` | No passwords appear in JSON config, history, logs, or generated artifacts during validation. | `implemented` | `engineering` | Manual validation record |
| `VAL-11` | Windows Event Log entries are written successfully during validation when enabled. | `implemented` | `engineering` | Event Viewer screenshot or exported event sample |
| `VAL-12` | Deletion behavior from the Files and History views is verified. | `implemented` | `engineering` | Manual validation record |
| `VAL-13` | Retention cleanup runs successfully during validation. | `implemented` | `engineering` | Manual validation record or audit event sample |
| `VAL-14` | Failure-mode validation is documented and run for SAP scripting disabled, keyring unavailable, audit unavailable, and missing logged-in SAP session conditions. | `required-next-release` | `engineering` | Failure-mode validation worksheet attached to release evidence bundle |
| `VAL-15` | A minimum release validation suite is defined and attached to the release evidence bundle. | `required-next-release` | `release-owner` | Release validation worksheet or test matrix |

## 10. Client Deployment and Handoff

| ID | Control | Status | Owner | Evidence |
|----|---------|--------|-------|----------|
| `HND-01` | The client receives only the signed packaged executable and approved supporting artifacts. | `required-next-release` | `release-owner` | Client handoff record and signed artifact list |
| `HND-02` | The client receives checksum verification instructions or equivalent integrity-verification guidance. | `required-next-release` | `release-owner` | Client handoff pack or release notes |
| `HND-03` | The optional keyring smoke-test executable is provided when target-machine validation is required. | `implemented` | `release-owner` | Client handoff record |
| `HND-04` | The client receives documentation covering storage paths, retention, audit behavior, and known limitations. | `implemented` | `release-owner` | Documentation bundle or distribution email |
| `HND-05` | Named client-side owners exist for endpoint deployment, SAP support, logging/SIEM integration, and operator support. | `client-owned` | `client` | Client responsibility matrix or deployment checklist |
| `HND-06` | User guidance covers profile handling, credential modes, exports, deletion, and cleanup expectations. | `required-next-release` | `release-owner` | Operator guide or client handoff instructions |
| `HND-07` | The support model covers SAP scripting issues, credential storage issues, Windows Event Log issues, and schedule/runtime issues. | `required-next-release` | `release-owner` | Support guide or release handoff record |

## 11. Assurance Boundaries

The following statements should remain explicit in client discussions:

- SAP Automation is a Windows-only desktop application.
- The application follows a local-first storage model.
- The application does not automatically email, upload, or externally transfer generated report content.
- Persistent SAP passwords are stored only in Windows Credential Manager when `stored_password` strategy is used.
- The application writes its own automation audit events to Windows Event Log when enabled and available.
- The application does not fully audit every manual SAP GUI action performed after login.
- Central retention, forwarding, monitoring, and review of audit logs remain client-environment responsibilities.
- Scheduled execution currently depends on SAP GUI and a usable logged-in SAP session.
- The repository does not currently include a full automated functional regression suite.
- The repository now contains automated executable staging and GitHub Release publication support, but client-trusted code-signing material and release approvals still remain operational controls.
- Direct dependency declarations live in `pyproject.toml`, while the reviewed locked release input lives in `uv.lock`.

## 12. Release Signoff Record

Record the specific release details below.

| Field | Value |
|-------|-------|
| Client / Environment | |
| Application Version | |
| Commit / Tag | |
| Build Date | |
| Dependency Review Date | |
| Validation Date | |
| Release Evidence Bundle Location | |
| Release Owner | |

## 13. Approvals

| Role | Name | Date | Approval Reference |
|------|------|------|--------------------|
| Release Owner | | | |
| Engineering Reviewer | | | |
| Security / Governance Reviewer | | | |
| Delivery / Business Approver | | | |

## 14. Exceptions and Risk Acceptances

Every exception must reference one or more checklist IDs.

| Checklist ID | Exception or Risk Acceptance | Approved By | Review Date | Evidence Reference |
|--------------|------------------------------|-------------|-------------|--------------------|
| | | | | |
