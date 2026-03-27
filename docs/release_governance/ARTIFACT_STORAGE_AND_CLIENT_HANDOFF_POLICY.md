# Artifact Storage and Client Handoff Policy

This document defines the baseline controls for `BRI-03` before release publication is automated.

## 1. Controlled Artifact Storage

Approved client-facing artifacts should be stored only in a controlled release location chosen by the release owner.

The storage location should:
- separate approved signed artifacts from draft or unsigned build outputs
- retain the final checksum file and release notes with the artifacts
- preserve the release evidence bundle reference
- limit write access to approved release personnel

## 2. Release Approval Rules

Before the client receives artifacts:
- the release owner confirms the correct version, commit or tag, and build date
- signing evidence is attached for every client-facing binary
- the release notes and exception records are complete
- the client handoff checklist is complete

## 3. Client Handoff Minimum Set

The client should receive only the approved handoff set:
- signed primary executable or installer
- signed keyring smoke-test executable if required for target-machine validation
- `SHA256SUMS.txt`
- release notes
- operator guide
- support responsibility matrix
- checksum or signature verification guidance

## 4. What Should Not Be Shared

Do not share:
- unsigned executables
- build directories
- raw local development logs unless explicitly approved
- draft release notes
- signing material or signing-service credentials

## 5. Delivery Record

Each release should record:

| Field | Value |
|-------|-------|
| Controlled storage location | |
| Final artifact list | |
| Delivery channel | |
| Recipient | |
| Delivery date | |
| Release owner approval reference | |

## 6. Integrity Guidance for the Client

At minimum, the client should be told:
- which files are approved for use
- how to verify the checksum file
- how to confirm the artifact is signed if that is part of the agreed operating model
- who to contact if the artifact differs from the approved release list
