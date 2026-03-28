# SAP Automation Documentation

This documentation set reflects the current application behavior as of March 26, 2026.

The older high-level and low-level design documents were removed because they no longer matched the shipped application. This folder is now organized around current runtime behavior rather than legacy design intent.

## Read This First

| Document | Purpose |
|----------|---------|
| [Current State and Limitations](CURRENT_STATE_AND_LIMITATIONS.md) | What works now, what was fixed, what is unsupported, and what still depends on the client environment |
| [Architecture](ARCHITECTURE.md) | Current component layout, data flow, storage model, and external dependencies |
| [Security and Data Handling](SECURITY_AND_DATA_HANDLING.md) | Credentials, storage, audit events, retention, deletion, and client-assurance wording |
| [Application Security and Release Checklist](APPLICATION_SECURITY_AND_RELEASE_CHECKLIST.md) | Client-ready release and assurance checklist covering security posture, dependency review, packaging, validation, and deployment sign-off |
| [Security Hardening Remediation Plan](SECURITY_HARDENING_REMEDIATION_PLAN.md) | Internal roadmap for closing open checklist items, phased into next-release and longer-term hardening work |
| [Release Templates](release_templates/README.md) | Fill-in templates for release notes, dependency review, validation, exceptions, and client handoff |
| [Release Governance](release_governance/README.md) | Controlled manual release guidance for evidence bundles, signing, artifact storage, and handoff |
| [Elastic Parse Guide](ELASTIC_PARSE_GUIDE.md) | Recommended Filebeat / Elastic decoding for Windows Event Log audit payloads |
| [Release Process](RELEASE_PROCESS.md) | `uv` lockfile, executable packaging, smoke test, GitHub Actions flow, and release-owner responsibilities |
| [Client Presentation Draft](CLIENT_PRESENTATION_DRAFT.md) | Supporting presentation content for client discussions |

## Current Product Summary

SAP Automation is a Windows desktop application for:
- connecting to SAP GUI through configured SAP Logon entries
- running monitoring transactions `SM50`, `SM51`, `ST06`, and `DB02`
- exporting local Excel, screenshot, and optional PDF outputs
- creating scheduled batches
- retaining data locally under `%LOCALAPPDATA%\SAP Automation\`
- logging application audit events to Windows Event Log

It is not currently:
- an email notification platform
- a general-purpose SAP extractor
- a web application
- a cross-platform application

## Source of Truth

If a document conflicts with the code, the code is authoritative. The documents above were rewritten to match the current codebase, especially:
- `src/presentation/flet/`
- `src/application/`
- `src/domain/`
- `src/infrastructure/`
- `src/core/`
- `src/export/`
