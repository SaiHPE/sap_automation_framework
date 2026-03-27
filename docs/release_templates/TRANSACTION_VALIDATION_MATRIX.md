# Transaction Validation Matrix

Use this matrix to close `VT-02` and the transaction coverage controls in the checklist.

## Release Context

| Field | Value |
|-------|-------|
| Application Version | |
| Commit / Tag | |
| Validation Date | |
| Validator | |
| Target SAP Environment | |

## Matrix

| Transaction | Scenario | Expected result | Status | Evidence reference | Notes |
|-------------|----------|-----------------|--------|--------------------|-------|
| `SM50` | Connect and run transaction | SAP transaction opens and data is captured | | | |
| `SM50` | Excel export | Excel file is created and opens correctly | | | |
| `SM50` | Screenshot capture if enabled | Screenshot file is created and viewable | | | |
| `SM50` | PDF output if enabled | PDF file is created and readable | | | |
| `SM50` | Batch inclusion if used | Batch run completes successfully | | | |
| `SM50` | Scheduled execution if used | Scheduled run completes successfully in target environment | | | |
| `SM51` | Connect and run transaction | SAP transaction opens and data is captured | | | |
| `SM51` | Excel export | Excel file is created and opens correctly | | | |
| `SM51` | Screenshot capture if enabled | Screenshot file is created and viewable | | | |
| `SM51` | PDF output if enabled | PDF file is created and readable | | | |
| `SM51` | Batch inclusion if used | Batch run completes successfully | | | |
| `SM51` | Scheduled execution if used | Scheduled run completes successfully in target environment | | | |
| `ST06` | Connect and run transaction | SAP transaction opens and data is captured | | | |
| `ST06` | Excel export | Excel file is created and opens correctly | | | |
| `ST06` | Screenshot capture if enabled | Screenshot file is created and viewable | | | |
| `ST06` | PDF output if enabled | PDF file is created and readable | | | |
| `ST06` | Batch inclusion if used | Batch run completes successfully | | | |
| `ST06` | Scheduled execution if used | Scheduled run completes successfully in target environment | | | |
| `DB02` | Connect and run transaction | SAP transaction opens and Space -> Databases data is captured | | | |
| `DB02` | Excel export | Excel file is created and opens correctly | | | |
| `DB02` | Screenshot capture if enabled | Screenshot file is created and viewable | | | |
| `DB02` | PDF output if enabled | PDF file is created and readable | | | |
| `DB02` | Batch inclusion if used | Batch run completes successfully | | | |
| `DB02` | Scheduled execution if used | Scheduled run completes successfully in target environment | | | |

## Output Review

- Export naming and storage paths reviewed:
- Screenshots reviewed:
- PDF formatting reviewed:
- History entry creation reviewed:
- Audit events for transaction and export activity reviewed:
