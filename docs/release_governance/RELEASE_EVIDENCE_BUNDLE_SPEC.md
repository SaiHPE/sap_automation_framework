# Release Evidence Bundle Spec

This document defines the minimum release evidence package for each client-facing SAP Automation release.

## 1. Purpose

The release evidence bundle is the archive that proves:
- what source revision was built
- what dependency set was reviewed
- what validation was completed
- what artifacts were signed
- what was handed to the client

It is the primary evidence artifact for closing `BRI-01` in [Security Hardening Remediation Plan](../SECURITY_HARDENING_REMEDIATION_PLAN.md).

## 2. Standard Location

Recommended local working location:

```text
reports\release_evidence\
```

Each release should have its own bundle folder named with the version and timestamp or approved release tag.

## 3. Standard Structure

```text
<bundle-root>\
  README.md
  00_release_record\
  01_dependencies\
  02_build_outputs\
  03_validation\
  04_signing\
  05_handoff\
```

## 4. Required Contents

### `00_release_record`

- release metadata file
- release notes
- exception and risk acceptance records
- completed checklist signoff reference

### `01_dependencies`

- snapshot of the direct dependency declaration used for the release
- `pip-freeze --all` output from the isolated build environment
- `pip list --format json` output from the isolated build environment
- vulnerability scan report
- vulnerability disposition record
- dependency review record
- SBOM when that control is enabled

### `02_build_outputs`

- build log
- artifact inventory
- `SHA256SUMS.txt`
- packaged executable names and version references

### `03_validation`

- completed release validation worksheet
- completed transaction validation matrix
- completed failure-mode validation worksheet
- optional screenshots or sample audit exports if used as evidence

### `04_signing`

- signing approval record
- signing log or operator record
- signature verification output
- post-signing checksum file if binaries changed after signing

### `05_handoff`

- client handoff checklist
- operator guide
- support responsibility matrix
- delivery record or approval reference

## 5. Completion Rules

A release evidence bundle is not complete until:
- the release notes are filled out
- dependency evidence is present and dated
- validation worksheets are completed
- signing evidence is attached for all client-facing binaries
- client handoff evidence is attached

## 6. Suggested Workflow

1. Create the bundle with `tools\release\new_release_evidence_bundle.ps1`.
2. Export dependency evidence with the scripts under `tools\release\`.
3. Run packaging and attach build outputs.
4. Perform signing and retain post-signing evidence.
5. Complete the validation and handoff templates.
6. Reference the finished bundle in the signoff section of [Application Security and Release Checklist](../APPLICATION_SECURITY_AND_RELEASE_CHECKLIST.md).
