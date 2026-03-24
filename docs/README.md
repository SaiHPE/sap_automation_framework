# SAP Automation Framework - Documentation

Welcome to the SAP Automation Framework documentation.

## Documents

| Document | Description |
|----------|-------------|
| [Security and Data Handling](SECURITY_AND_DATA_HANDLING.md) | Storage, retention, credential handling, and client assurance answers |
| [Release Process](RELEASE_PROCESS.md) | Packaging workflow, smoke test, checksums, and release maintenance |
| [Architecture](ARCHITECTURE.md) | System architecture, technology stack, component diagrams |
| [High-Level Design](HIGH_LEVEL_DESIGN.md) | Module overview, design decisions, integration points |
| [Low-Level Design](LOW_LEVEL_DESIGN.md) | Data structures, APIs, sequence diagrams, file layout |

## Current Guidance

Use [Security and Data Handling](SECURITY_AND_DATA_HANDLING.md) as the source of truth for credential storage, managed paths, retention, and client assurance wording. Use [Release Process](RELEASE_PROCESS.md) as the source of truth for packaged builds and release checks. Older design documents still describe the pre-hardening storage model and should be treated as historical background until they are fully refreshed.

## Quick Start

### Prerequisites
- Windows 10/11
- Python 3.10+
- SAP GUI 7.70+ with Scripting enabled

### Installation
```bash
pip install -r requirements.txt
```

### Running
```bash
run_gui.bat
```

## Features Summary

- **Dashboard**: Connect to SAP, run individual transactions
- **Batches**: Create transaction batches with scheduling
- **Reports**: Excel exports, PDF reports, screenshots
- **Email**: Automated notifications on batch completion
- **Scheduling**: Daily scheduled batch execution

## Support

For issues or questions, refer to the design documents or contact the development team.
