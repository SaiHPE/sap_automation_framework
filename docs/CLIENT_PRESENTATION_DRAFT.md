# SAP Automation Client Presentation Draft

Use this draft to build a short client-facing PowerPoint. It is written for an audience focused on audit trails, data handling, and assurance.

## Slide 1: Title

**Title**
- SAP Automation for SAP Monitoring Transactions

**Subtitle**
- Local monitoring automation with controlled storage, audit logging, and no automatic outbound data transfer

**Speaker notes**
- This application is a desktop tool used for SAP monitoring transactions only.
- It is designed to automate routine monitoring checks while keeping generated files local and producing an auditable trail of key actions.

---

## Slide 2: What the Application Does

**Slide title**
- Scope of the Application

**Bullets**
- Automates SAP monitoring transactions from a packaged Windows desktop application
- Current implemented transactions are `SM50`, `SM51`, `ST06`, and `DB02`
- Captures monitoring outputs into Excel, screenshots, and optional PDF reports
- Supports manual runs and scheduled monitoring batches

**Speaker notes**
- The tool is not a general-purpose SAP data extraction platform.
- It is currently limited to operational monitoring transactions.
- It does not create or update SAP business records.

---

## Slide 3: Why Customer Data Risk Is Reduced

**Slide title**
- Why Customer Data Does Not Leave by Default

**Bullets**
- The application is used only for monitoring transactions, not customer/business process transactions
- Generated Excel, PDF, and screenshot files are stored locally on the client workstation
- The application does not automatically email, upload, or sync report files outside the workstation
- SAP passwords are not stored in app files or report outputs

**Speaker notes**
- The most important point for the client is that report content stays local by default.
- The only data expected to move centrally is audit metadata through the client's existing Windows logging pipeline.
- Monitoring outputs may still contain operational information such as server names or usernames, so they should still be treated as controlled internal data.

---

## Slide 4: Data Storage Model

**Slide title**
- How Data Is Stored

**Bullets**
- SAP credentials are stored only in Windows Credential Manager
- App configuration and execution history are stored under `%LOCALAPPDATA%\\SAP Automation\\config\\`
- Generated files are stored under `%LOCALAPPDATA%\\SAP Automation\\exports\\`
- Debug logs are stored under `%LOCALAPPDATA%\\SAP Automation\\logs\\`

**Suggested visual**
- Simple three-box diagram:
  - Windows Credential Manager
  - Local AppData config/history
  - Local exports/logs

**Speaker notes**
- No password is written into `profiles.json`, local logs, or report files.
- This keeps secrets out of the application's own local storage.

---

## Slide 5: Audit Trail and Evidence

**Slide title**
- Audit Trail Design

**Bullets**
- Security-relevant events are written to Windows Event Log when Windows Event Log audit is enabled
- Support logs are kept locally and rotated separately
- Audit events include application start/stop, profile changes, credential create/delete, SAP connect, transaction start/end, export creation, deletion actions, retention cleanup, and settings changes
- Audit events are available for forwarding through the client's existing Windows Event Forwarding or SIEM controls

**Speaker notes**
- This gives the client a native Windows audit trail instead of relying only on application log files.
- The audit stream is intended for retention, search, and assurance.
- Audit events contain action metadata, not report payloads or passwords.
- The application writes the Windows Event Log entry; central forwarding and retention are still client environment controls.

---

## Slide 6: Retention and Deletion

**Slide title**
- Retention, Viewing, and Deletion Controls

**Bullets**
- Exported files can be viewed in the app or opened locally with standard Windows applications
- Users can delete exported files from the Files screen
- Users can delete execution history rows from the History screen
- A retention cleanup process removes expired local exports, history, and debug logs
- Default retention is 30 days for exports, 90 days for history, and 30 days for local debug logs

**Speaker notes**
- This supports a controlled local lifecycle instead of unlimited file growth.
- Retention settings are configurable in the application.
- Cleanup can be run manually from Settings and is also scheduled daily when the application scheduler is running.

---

## Slide 7: Deployment and Operational Model

**Slide title**
- Deployment Model

**Bullets**
- Delivered as a packaged Windows EXE
- End users do not need Python or separate package installs
- External prerequisite is SAP GUI for Windows with scripting enabled
- Application data is created in the current user's local profile on first run

**Speaker notes**
- For rollout, the client mainly needs SAP GUI, the packaged application, and their normal Windows controls.
- We also provide a keyring smoke-test executable to verify the Windows credential backend on target machines.

---

## Slide 8: IRAP-Aligned Assurance Position

**Slide title**
- Assurance Position

**Bullets**
- Audit events are designed for central retention through Windows logging controls
- Local report files remain on the workstation by default
- Persistent credentials are stored in Windows Credential Manager, not in app files
- The application supports an IRAP-aligned operating model when used with the client's existing Windows logging and SIEM controls

**Speaker notes**
- Be careful not to over-claim.
- The correct wording is IRAP-aligned design or IRAP-aligned operating model, not a statement that the application itself is formally IRAP certified.
- Central retention still depends on the client's environment.

---

## Slide 9: Key Limitations and Assumptions

**Slide title**
- Current Scope and Assumptions

**Bullets**
- Current transaction scope is monitoring only: `SM50`, `SM51`, `ST06`, and `DB02`
- No automatic external transfer of report content is implemented
- Central audit retention depends on the client's Windows Event Forwarding or SIEM setup
- Endpoint hardening and workstation access control remain client-managed controls

**Speaker notes**
- This slide builds trust because it shows exactly where the application boundary ends.
- It also makes clear that this is a tightly scoped monitoring tool, not a data export platform.

---

## Slide 10: Closing / Recommended Message

**Slide title**
- Recommended Summary

**Bullets**
- Local monitoring automation for SAP operational transactions
- No automatic outbound movement of report content
- Native audit trail through Windows Event Log
- Credentials stored in Windows Credential Manager
- Suitable for controlled client environments focused on monitoring and assurance

**Speaker notes**
- A strong final line is:
- "This tool is intended to reduce manual monitoring effort while keeping generated monitoring data local and preserving an auditable trail of what was run, when it was run, and by whom."

---

## Optional Appendix Slide: Example Client Answers

**Will log retention and storage satisfy IRAP requirements?**
- The application supports an IRAP-aligned operating model by writing audit events to Windows Event Log, but central retention still depends on the client's log-forwarding, SIEM, and record-retention controls.

**How is the data stored, viewed, moved, and deleted?**
- Secrets are stored in Windows Credential Manager, app metadata is stored locally under `%LOCALAPPDATA%\\SAP Automation\\`, report files remain local by default, and local artifacts can be viewed or deleted through the app.

**Does this require new software packages?**
- No new end-user package installs are required beyond SAP GUI and the packaged SAP Automation executable.
