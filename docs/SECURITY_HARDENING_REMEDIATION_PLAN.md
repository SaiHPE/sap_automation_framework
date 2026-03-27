# Security Hardening Remediation Plan

This document is the internal engineering and operations roadmap for SAP Automation hardening work that is not yet fully implemented as of March 26, 2026.

Use this document together with [Application Security and Release Checklist](APPLICATION_SECURITY_AND_RELEASE_CHECKLIST.md). The checklist is the release-signoff artifact. This document explains how the open checklist items will be closed, in what order, and what evidence is required.

Repo status note: the repository now contains `pyproject.toml`, `uv.lock`, SBOM and audit generation scripts, executable-packaging helpers, GitHub Actions workflows, and initial offline automated tests. This plan remains the backlog for release-by-release use, approval, trusted signing material, and any controls that still require operational closure.

## 1. Prioritization

| Priority | Meaning |
|----------|---------|
| `P0` | Required before the next client-facing release |
| `P1` | Next hardening wave after the baseline release gate is in place |
| `P2` | Longer-term uplift for stronger release integrity and governance maturity |

## 2. Baseline Outcome for the Next Client Release

The next client-facing release should not proceed until the following baseline outcomes are complete:

- the exact approved dependency set is captured for the release
- an isolated dependency vulnerability scan is recorded
- a release evidence bundle is assembled and archived
- a manual signing procedure and signing evidence requirement are documented
- a minimum release validation suite is defined and attached to the release evidence bundle
- manual validation covers `SM50`, `SM51`, `ST06`, and `DB02`
- failure-mode validation is documented for the known environment and runtime dependencies
- release notes, exception templates, and client handoff evidence are defined

## 3. Dependency Governance

### `DG-01` Approved Dependency Manifest Per Release

- Addresses checklist items: `SUP-01`, `SUP-02`, `REL-01`
- Problem: the repository uses version-range requirements and does not currently archive the exact dependency set used for a specific release.
- Current state: `pyproject.toml` and `uv.lock` now define the reviewed dependency input, and release tooling can export a per-release dependency manifest, but a completed release still depends on running and archiving that evidence.
- Target state: every release records the exact installed dependency set from an isolated build environment and archives it with the release evidence bundle.
- Priority: `P0`
- Owner role: `engineering`
- Concrete deliverable: documented procedure and template for generating a release dependency manifest, plus an evidence-bundle slot that requires it.
- Dependencies: none
- Evidence of completion: a saved dependency manifest attached to the release evidence bundle and referenced in the signoff record.

### `DG-02` Isolated Vulnerability Scan and Release Gate

- Addresses checklist items: `SUP-03`, `SUP-04`, `SUP-10`
- Problem: dependency review is described at a policy level, but there is no required release-by-release vulnerability scan or formal finding disposition record.
- Current state: documentation mentions quarterly review and urgent rebuilds, but there is no required isolated scan output archived per release.
- Target state: every release candidate includes an isolated vulnerability scan report and an explicit disposition for any findings that affect the approved package set.
- Priority: `P0`
- Owner role: `engineering`
- Concrete deliverable: a documented release step for running the scan in an isolated environment, a finding-disposition template, and an evidence-bundle requirement for the report.
- Dependencies: `DG-01`
- Evidence of completion: saved scan report, scan date, and signed disposition record in the release evidence bundle.

### `DG-03` Runtime Dependency Surface Review

- Addresses checklist items: `SUP-05`
- Problem: the current runtime dependency declaration includes `flet[all]`, which may be broader than the desktop runtime actually requires.
- Current state: the runtime dependency set has been reduced from `flet[all]` to `flet[desktop]`, but the remaining desktop dependency surface should still be reviewed and justified release by release.
- Target state: the release team either reduces the dependency to the minimum validated runtime set or records a documented acceptance of the broader dependency surface.
- Priority: `P1`
- Owner role: `engineering`
- Concrete deliverable: a dependency review note that lists why each retained runtime dependency is needed, plus an updated dependency declaration if reduction is possible without breaking packaging or runtime behavior.
- Dependencies: `DG-01`
- Evidence of completion: dependency review note and, if reduced, the updated runtime dependency declaration.

### `DG-04` Locked Release Inputs

- Addresses checklist items: `SUP-06`
- Problem: capturing the approved dependency manifest is a baseline control, but it does not yet make the build input itself reproducible or hash-verified.
- Current state: release inputs are still ultimately sourced from version-range requirements rather than a locked manifest, wheelhouse, or equivalent controlled input.
- Target state: releases are built from a locked dependency input such as an exact approved lock, generated frozen manifest, or controlled wheelhouse rather than open-ended live resolution.
- Priority: `P1`
- Owner role: `engineering`
- Concrete deliverable: documented locked-input approach, update to the release process, and required storage location for the locked release input.
- Dependencies: `DG-01`, `DG-02`
- Evidence of completion: locked release input artifact referenced in the release evidence bundle.

### `DG-05` SBOM Generation and Archival

- Addresses checklist items: `SUP-07`
- Problem: there is no current SBOM output for packaged releases.
- Current state: the release process generates EXEs, a smoke-test result, and hashes, but no SBOM.
- Target state: every distributed build has an archived SBOM that can be used for later review, incident response, or client assurance.
- Priority: `P1`
- Owner role: `engineering`
- Concrete deliverable: SBOM generation step, documented storage location, and evidence-bundle requirement.
- Dependencies: `DG-01`
- Evidence of completion: SBOM file attached to the release evidence bundle.

### `DG-06` Immutable Release Automation Dependencies

- Addresses checklist items: `SUP-08`
- Problem: when release automation is introduced or expanded, mutable external automation dependencies would create a new supply-chain risk.
- Current state: the repository now contains GitHub Actions workflows that use version-pinned action references, but they do not yet use immutable commit SHAs.
- Target state: any future release automation uses immutable-pinned external actions, tools, and templates.
- Priority: `P2`
- Owner role: `engineering`
- Concrete deliverable: release automation design standard requiring immutable references and dependency review for external workflow components.
- Dependencies: `BRI-04`
- Evidence of completion: release automation design document or pinned workflow configuration.

## 4. Build and Release Integrity

### `BRI-01` Release Evidence Bundle

- Addresses checklist items: `REL-10`, `REL-11`
- Problem: the repository has build outputs and a smoke test, but there is no single required release evidence package.
- Current state: outputs such as the built EXEs and `SHA256SUMS.txt` exist, but dependency review, validation, and exception evidence are not assembled into one release record.
- Target state: every client-facing release includes an evidence bundle containing build metadata, hashes, smoke-test result, dependency manifest, vulnerability scan output, validation worksheet, release notes, and exceptions.
- Priority: `P0`
- Owner role: `release-owner`
- Concrete deliverable: evidence-bundle template, required contents list, and archive location recorded in the checklist signoff section.
- Dependencies: `DG-01`, `DG-02`, `VT-01`, `OG-01`
- Evidence of completion: archived evidence bundle referenced in the release signoff record.

### `BRI-02` Manual Signing Procedure and Signing Evidence

- Addresses checklist items: `SEC-07`, `REL-07`, `REL-08`
- Problem: code signing is required operationally but is not described as a formal controlled process with required evidence and approvals.
- Current state: documentation states that signing is required outside the repository, but there is no formal procedure, evidence checklist, or approval record.
- Target state: signing is performed through a documented manual process that identifies who can sign, what must be signed, when hashes must be regenerated, and what evidence must be retained.
- Priority: `P0`
- Owner role: `security/governance`
- Concrete deliverable: manual signing procedure, approval template, and required post-signing evidence list.
- Dependencies: `BRI-01`
- Evidence of completion: signed procedure document, signing record, and post-signing hash record in the release evidence bundle.

### `BRI-03` Artifact Storage, Approval, and Client Handoff Controls

- Addresses checklist items: `REL-09`, `HND-01`, `HND-02`
- Problem: the repository does not currently define where signed artifacts live, who approves release publication, or how the client receives integrity-verification guidance.
- Current state: release outputs are generated locally and signing is external, but controlled storage and client handoff evidence are not formally defined.
- Target state: signed artifacts are stored in a controlled location, release approval is recorded, and the client receives only approved artifacts plus verification instructions.
- Priority: `P0`
- Owner role: `release-owner`
- Concrete deliverable: artifact storage policy, approval record template, and client handoff package template including checksum verification guidance.
- Dependencies: `BRI-01`, `BRI-02`, `OG-02`
- Evidence of completion: release storage reference, approval record, and client handoff pack.

### `BRI-04` Protected Release Workflow and Signing Automation Design

- Addresses checklist items: `SUP-08`
- Problem: manual controls are the baseline for the next release, but stronger long-term release integrity will require protected automation and separation of duties.
- Current state: GitHub Actions now builds tagged releases, but signing is still manual and approval boundaries are still operational rather than automated.
- Target state: a documented design exists for controlled release automation, signing automation, approval gates, and immutable-pinned workflow dependencies.
- Priority: `P2`
- Owner role: `security/governance`
- Concrete deliverable: design for protected release workflow and signing automation with approval boundaries and immutable dependency requirements.
- Dependencies: `BRI-02`, `DG-06`
- Evidence of completion: approved workflow design document.

## 5. Validation and Testing

### `VT-01` Minimum Release Validation Suite

- Addresses checklist items: `VAL-15`
- Problem: the repository has manual validation expectations, but there is no formal minimum release validation suite attached to each release.
- Current state: the docs reference manual validation and a keyring smoke test, but there is no standard release worksheet.
- Target state: every release includes a minimum validation suite covering application startup, connection flow, transaction scope, exports, audit events, deletion behavior, and retention cleanup.
- Priority: `P0`
- Owner role: `release-owner`
- Concrete deliverable: release validation worksheet template and required evidence list.
- Dependencies: none
- Evidence of completion: completed validation worksheet in the release evidence bundle.

### `VT-02` Transaction Validation Matrix for `SM50`, `SM51`, `ST06`, and `DB02`

- Addresses checklist items: `VAL-03`, `VAL-04`, `VAL-05`, `VAL-06`, `VAL-07`, `VAL-08`
- Problem: the release checklist expects manual validation, but the exact matrix for transaction coverage and export outputs is not defined.
- Current state: the supported scope is documented, but the validation steps for each supported transaction and output combination are not standardized.
- Target state: the release process includes a repeatable transaction validation matrix covering `SM50`, `SM51`, `ST06`, and `DB02`, plus screenshots, PDF output where enabled, batch execution, and scheduling where applicable.
- Priority: `P0`
- Owner role: `engineering`
- Concrete deliverable: manual validation matrix template with pass/fail capture and evidence expectations.
- Dependencies: `VT-01`
- Evidence of completion: completed validation matrix in the release evidence bundle.

### `VT-03` Failure-Mode Validation Scenarios

- Addresses checklist items: `VAL-14`
- Problem: known dependency and environment failure modes are documented, but there is no required validation worksheet for them.
- Current state: the docs describe failure conditions such as SAP scripting disabled, keyring unavailable, audit unavailable, and missing logged-in SAP session, but release validation does not formally exercise them.
- Target state: the release process includes documented failure-mode scenarios and expected operator-facing outcomes for the known high-risk conditions.
- Priority: `P0`
- Owner role: `engineering`
- Concrete deliverable: failure-mode validation worksheet and expected-result guide.
- Dependencies: `VT-01`
- Evidence of completion: completed failure-mode worksheet in the release evidence bundle.

### `VT-04` Offline Automated Test Coverage

- Addresses checklist items: none directly; supports the longer-term reduction of manual release risk.
- Problem: the repository has no broader automated regression suite beyond the keyring smoke test.
- Current state: automated validation is limited to packaging checks and the keyring smoke test.
- Target state: non-SAP-dependent logic such as config handling, retention behavior, and audit payload construction has offline automated test coverage.
- Priority: `P1`
- Owner role: `engineering`
- Concrete deliverable: initial automated test suite for non-SAP-dependent components plus a documented local test command.
- Dependencies: none
- Evidence of completion: test files in the repository and passing local test output.

## 6. Operational and Governance Controls

### `OG-01` Release Notes and Exception Templates

- Addresses checklist items: `REL-10`
- Problem: release metadata, limitations, and exceptions are expected for signoff, but there is no formal template.
- Current state: the docs describe what should be validated, but there is no standard release-note or exception format.
- Target state: the release process uses standard templates for release notes, known limitations, and exception/risk-acceptance records.
- Priority: `P0`
- Owner role: `release-owner`
- Concrete deliverable: release-note template and exception template linked from the checklist.
- Dependencies: none
- Evidence of completion: templates stored in the docs set or release pack and used in the release evidence bundle.

### `OG-02` Client Handoff Evidence and Responsibility Matrix

- Addresses checklist items: `HND-06`, `HND-07`
- Problem: the client handoff currently has supporting docs, but there is no explicit operator guide or support matrix for release delivery.
- Current state: documentation covers security, storage, and limitations, but user guidance and support escalation ownership are not packaged as release handoff artifacts.
- Target state: every client release includes a handoff package covering profile handling, credential modes, exports, deletion, cleanup expectations, and named support responsibilities.
- Priority: `P0`
- Owner role: `release-owner`
- Concrete deliverable: client handoff checklist, operator guide, and support responsibility matrix.
- Dependencies: `BRI-03`
- Evidence of completion: client handoff pack attached to the release evidence bundle.

### `OG-03` Incident-Response Playbook for Package, Signing, and Artifact Compromise

- Addresses checklist items: none directly; supports future operational resilience.
- Problem: the current support lifecycle mentions urgent rebuilds, but there is no detailed incident-response playbook for malicious package publishes, signing-path compromise, or artifact tampering.
- Current state: high-level response intent exists, but roles, containment steps, evidence handling, and client-notification expectations are not documented.
- Target state: the team has a documented playbook covering detection, containment, rebuild, client communication, and evidence preservation for package, signing, and artifact compromise scenarios.
- Priority: `P2`
- Owner role: `security/governance`
- Concrete deliverable: incident-response playbook for release pipeline and package-supply-chain incidents.
- Dependencies: `BRI-02`, `BRI-03`
- Evidence of completion: approved playbook in the docs or release-governance set.

## 7. Phase Summary

| Phase | Required outcomes |
|-------|-------------------|
| `P0` | `DG-01`, `DG-02`, `BRI-01`, `BRI-02`, `BRI-03`, `VT-01`, `VT-02`, `VT-03`, `OG-01`, `OG-02` |
| `P1` | `DG-03`, `DG-04`, `DG-05`, `VT-04` |
| `P2` | `DG-06`, `BRI-04`, `OG-03` |
