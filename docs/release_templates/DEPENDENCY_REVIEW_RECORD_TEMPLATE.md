# Dependency Review Record

## Release Context

| Field | Value |
|-------|-------|
| Application Version | |
| Commit / Tag | |
| Review Date | |
| Reviewer | |
| Build environment | |

## Direct Runtime Dependency Review

Document why each direct dependency is needed for the shipped Windows desktop application.

| Dependency | Declared in repo | Runtime purpose | Needed for packaged client runtime | Notes |
|------------|------------------|-----------------|------------------------------------|-------|
| `flet[all]` | | | | |
| `pywin32` | | | | |
| `pandas` | | | | |
| `openpyxl` | | | | |
| `reportlab` | | | | |
| `keyring` | | | | |
| `Pillow` | | | | |
| `apscheduler` | | | | |

## Release Package Evidence

| Artifact | Reference |
|----------|-----------|
| Direct dependency declaration snapshot | |
| `pip-freeze --all` output | |
| `pip list --format json` output | |
| Vulnerability scan report | |
| SBOM | |

## Advisory Review Summary

| Item | Result |
|------|--------|
| Current advisories reviewed at build time | |
| Critical findings present | |
| Actively exploited findings present | |
| Findings requiring disposition record | |

## `flet[all]` Surface Review

- Decision: `retain / reduce`
- Justification:
- If reduced, updated dependency declaration reference:
- If retained, explicit release acceptance note:

## Reviewer Conclusion

- Dependency set approved for this release: `yes / no`
- Required follow-up before release:
