# Manual Signing Procedure

This document defines the controlled manual signing process for SAP Automation client-facing artifacts.

It is the baseline control for `BRI-02` until signing is automated in a protected pipeline.

## 1. Scope

Artifacts that must be signed before client distribution:
- the primary client-facing executable or installer
- `SAP_Automation_KeyringSmoke.exe` if it will be provided outside engineering
- any future client-facing installer bootstrapper or setup executable

## 2. Pre-Signing Preconditions

Before signing begins, confirm:
- the release was built from the approved commit or tag
- the release evidence bundle exists
- the release notes, dependency review, and validation records are underway
- the artifacts to be signed are listed and their pre-signing hashes are recorded
- the signer is authorized to use the signing identity

## 3. Signing Sequence

1. Record the release version, commit or tag, and artifact list in the release evidence bundle.
2. Record pre-signing hashes for all artifacts that will be signed.
3. Sign the inner executables first.
4. If an installer is used, build the installer after the inner binaries are finalized and then sign the installer last.
5. Verify signatures on every signed artifact.
6. Regenerate `SHA256SUMS.txt` after signing if the artifact bytes changed.
7. Archive the signing record, verification output, and post-signing hashes in the release evidence bundle.

## 4. Minimum Retained Evidence

Required evidence:
- signer identity or approved signing service used
- date and time of signing
- list of signed artifacts
- signature verification result
- post-signing checksum file
- approval reference authorizing distribution

## 5. Signing Secret Handling

- Signing certificates, tokens, API credentials, and passwords must remain outside the repository.
- Access to signing material must be limited to approved signers or an approved signing service.
- Signing material must not be copied into release notes, scripts, screenshots, or bundle templates.

## 6. Approval Record

Use the release evidence bundle to record:

| Field | Value |
|-------|-------|
| Release version | |
| Commit / Tag | |
| Signer | |
| Signing method | |
| Artifact list | |
| Verification completed | |
| Post-signing checksums attached | |
| Approval reference | |

## 7. Recommended Direction

For the longer-term automated model:
- use a dedicated signing boundary separate from the build environment
- prefer remote signing or a managed signing service over exporting certificate material to developer workstations
- sign the final installer that will be handed to the client, not just the unpackaged EXE
