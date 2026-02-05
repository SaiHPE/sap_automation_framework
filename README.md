# SAP Automation Framework

A robust Python-based framework for running SAP GUI VBS recordings and capturing SAP screenshots with automatic login, session management, and comprehensive logging. Perfect for automating repetitive SAP tasks and system monitoring while maintaining reliability and security.

## 🚀 Quick Start

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/SAP_Automation.git
   cd SAP_Automation
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Verify setup**
   ```bash
   python setup_check.py
   ```

4. **Run your first automation**
   ```bash
   run_automation.bat
   ```

## 📋 Prerequisites

### System Requirements
- **Windows 10/11** (64-bit recommended)
- **SAP GUI 7.40+** with Scripting enabled
- **Python 3.8+** (3.10+ recommended)
- **Windows Script Host** (included with Windows)

### SAP Configuration
Before using this framework, ensure your SAP environment is properly configured:

#### Client-Side Configuration
1. Open SAP Logon (do not log into a system)
2. Click the menu icon → **Options**
3. Go to **Security** tab → **Security Settings**
4. Change the following from "Ask" to "Allow":
   - File Export
   - File Import  
   - Execute

#### Server-Side Configuration
- Ensure `sapgui/user_scripting = TRUE` is set on your SAP application server
- Contact your SAP Basis/IT team if scripting is disabled

#### Enable SAP GUI Scripting
1. Open SAP GUI
2. Go to **Options** → **Accessibility & Scripting**
3. Check **Enable Scripting**
4. Restart SAP GUI

## 🛠️ Installation

### Method 1: Git Clone (Recommended)
```bash
# Clone the repository
git clone https://github.com/yourusername/SAP_Automation.git
cd SAP_Automation

# Install Python dependencies
pip install -r requirements.txt

# Verify installation
python setup_check.py
```

### Method 2: Download ZIP
1. Download the repository as ZIP from GitHub
2. Extract to your desired location
3. Open Command Prompt/PowerShell in the extracted folder
4. Run: `pip install -r requirements.txt`
5. Run: `python setup_check.py`

## 📖 Usage

The framework provides two modes of operation:
1. **VBS Runner Mode (Export)** - Execute recorded SAP GUI scripts from `tcode_export/`
2. **Screenshot Mode (Batches)** - Execute VBS batches from `screenshot_batches/<batch>/` and capture screenshots into a Word report

### Running the Automation

```bash
run_automation.bat
```

The workflow is:
1. **Select Mode** - Choose VBS Runner or Screenshot Mode
2. **Enter Credentials** - SAP credentials are required every run (not stored)
3. **Execute** - Run your automation

---

## 📷 Screenshot Mode

Screenshot Mode runs a **batch folder** containing multiple `.vbs` scripts (executed **alphabetically**) and captures the SAP window screenshot after each script. All screenshots are appended into a single `.docx` report saved inside the batch folder.

### Batch folder structure

Create folders under `screenshot_batches/`:

```
SAP_Automation/
  screenshot_batches/
    batch1/
      ST06.vbs
      SM21.vbs
      screenshots/
        20251218_110012.docx
```

### Progress Output

During execution, you'll see real-time progress:

```
Starting execution of 4 VBS file(s)...
Press Ctrl+C to stop.

--------------------------------------------------
[1/4] Running ST06.vbs... OK - System operating normally
[2/4] Running DB01.vbs... OK - Database connected
[3/4] Running AL08.vbs... OK - 15 users logged in
[4/4] Running SM51.vbs... OK - All servers running
--------------------------------------------------

Completed: 4 succeeded, 0 failed

Screenshot capture completed!
Report saved to: screenshot_batches/daily_monitoring/screenshots/20250116_143022.docx
```

### Screenshot Output

Reports are saved inside the selected batch folder:
```
screenshot_batches/daily_monitoring/screenshots/20250116_143022.docx
```

Each document contains:
- Report header with batch name and timestamp
- Screenshot for each VBS step with metadata
- Summary section with execution statistics

### Command Line Usage

```bash
python tcode_screenshot.py --batch "daily_monitoring" --connection "Your SAP System" --timeout 60
```

| Option | Description | Required |
|--------|-------------|----------|
| `--batch` | Batch folder name under `screenshot_batches/` | Yes |
| `--batch-dir` | Optional full/relative path to the batch folder (overrides `--batch`) | No |
| `--connection` | SAP Logon entry name | No |
| `--timeout` | Timeout per VBS in seconds | No (default: 30) |

---

## 🎬 VBS Runner Mode

VBS Runner Mode executes recorded SAP GUI scripts (`.vbs` files) from `tcode_export/`.

### Recording SAP Tasks

1. **Record your SAP task:**
   - Open SAP GUI → **Script Recording & Playback**
   - Click **Record** and perform your SAP operations
   - Click **Stop** when finished
   - Save as `your_task.vbs` in any folder

2. **Tips for better recordings:**
   - Use relative paths for file operations
   - Avoid hardcoded file paths
   - Test your recording manually before automation

### Using VBS Mode

```bash
run_automation.bat
# Select [V] for VBS Runner Mode
# Enter credentials...
# Select a VBS file from tcode_export/
```

### Command Line Usage

```bash
python vbs_runner.py --vbs "C:\path\to\your_task.vbs" --connection "Your SAP Logon Entry" --timeout 1800
```

Note: When using `run_automation.bat`, the VBS selection list is populated from `tcode_export/`.

| Option | Description | Default |
|--------|-------------|---------|
| `--vbs` | Path to VBS file to execute | Required |
| `--connection` | SAP Logon entry name | Interactive prompt |
| `--timeout` | VBS execution timeout (seconds) | 1800 (30 min) |

### Environment Variables (for CI/CD)

```powershell
# Set environment variables
$env:SAP_CLIENT="100"
$env:SAP_USER="your_username" 
$env:SAP_PASSWORD="your_password"
$env:SAP_LANGUAGE="EN"
$env:SAP_CONNECTION_NAME="Your SAP Logon Entry"

# Run VBS automation
python vbs_runner.py --vbs "C:\path\to\your_task.vbs"

# Or run Screenshot automation
python tcode_screenshot.py --batch "monitoring"
```

---

## 📁 Project Structure

```
SAP_Automation/
├── README.md                 # This documentation
├── requirements.txt          # Python dependencies
├── run_automation.bat        # Interactive batch launcher
├── run_gui.bat               # GUI launcher
├── sap_gui.py                # GUI application (Tkinter)
├── sap_session.py           # Shared SAP session management
├── vbs_runner.py            # VBS execution engine
├── tcode_screenshot.py      # Screenshot batch automation
├── screenshot_capture.py    # Screenshot capture and docx builder
├── setup_check.py           # Environment validator
├── tcode_export/            # VBS scripts for export workflows
│   └── **/*.vbs
├── screenshot_batches/      # Screenshot batches (folders)
│   └── <batch>/
│       ├── *.vbs
│       └── screenshots/
│           └── <timestamp>.docx
└── *.log                   # Log files
```

## 📊 Outputs and Logging

### Screenshot Reports
- Location: `screenshot_batches/<batch>/screenshots/<timestamp>.docx`
- Format: Word document with screenshots, metadata, and summary
- No Microsoft Word required (uses python-docx library)

### VBS Export Files
- Exports are saved in the same folder as your `.vbs` file
- If your recording uses relative paths, files will appear next to the script
- Hardcoded paths in recordings will use those locations instead

### Log Files
- VBS Mode: `sap_vbs_runner_YYYYMMDD_HHMMSS.log`
- Screenshot Mode: `sap_screenshot_YYYYMMDD_HHMMSS.log`
- Contains: Execution details, errors, SAP session info
- Auto-cleanup: Keeps last 10 log files

### Session Management
- Automatic session detection and attachment
- Fallback to new login if no existing session
- Session locking prevents concurrent runs
- Secure credential handling (cleared from memory after use)

## 🔧 Troubleshooting

### Common Issues

#### "SAP GUI scripting not available"
**Solution:** Enable scripting in SAP GUI:
- Options → Accessibility & Scripting → Enable Scripting
- Restart SAP GUI

#### "Connection name not found"
**Solution:** Use exact Logon entry name from SAP Logon:
- Check SAP Logon for exact entry names
- Leave blank in batch script for interactive selection

#### "Permission denied" or "Access denied"
**Solution:** Configure SAP security settings:
- SAP Logon → Options → Security → Security Settings
- Set File Export, File Import, Execute to "Allow"

#### "VBS timed out"
**Solution:** 
- Increase timeout: `--timeout 3600` (1 hour)
- Check if SAP session is responsive
- Review VBS script for infinite loops

#### "Object required" or "Element not found"
**Solution:**
- Ensure SAP session is active and responsive
- Check if UI elements changed since recording
- Re-record problematic parts of the script

#### "SAP window not found" (Screenshot Mode)
**Solution:**
- Ensure SAP GUI is open and visible
- Check that the SAP window is not minimized
- Wait a moment after login before running screenshots

### Debug Mode
For detailed debugging, check the log file:
```bash
# View latest VBS log
Get-Content sap_vbs_runner_*.log | Select-Object -Last 50

# View latest Screenshot log
Get-Content sap_screenshot_*.log | Select-Object -Last 50
```

### Session Lock Issues
If you get "Another SAP automation is running" error:
```bash
# Remove stale lock file
Remove-Item sap_automation.lock -ErrorAction SilentlyContinue
```

## 🔒 Security Features

- **No credential storage:** Credentials are required every time the .bat runs
- **Memory cleanup:** Passwords are securely cleared after login
- **Session isolation:** Each run uses dedicated session management
- **Audit trail:** Complete logging of all operations

## 🚀 Advanced Usage

### Batch Processing (VBS Mode)
Process multiple VBS files:
```powershell
$vbsFiles = Get-ChildItem "C:\SAP_Scripts\*.vbs"
foreach ($vbs in $vbsFiles) {
    python vbs_runner.py --vbs $vbs.FullName --connection "Your SAP System"
}
```

### Scheduled Screenshot Monitoring
1. Create a batch folder with `.vbs` files under `screenshot_batches/`.
2. Create a `.bat` file for your monitoring routine:
   ```batch
   @echo off
   set SAP_CLIENT=100
   set SAP_USER=your_user
   set SAP_PASSWORD=your_password
   set SAP_CONNECTION_NAME=Your SAP System
   python tcode_screenshot.py --batch "daily_check"
   ```
3. Schedule it in Windows Task Scheduler
4. Reports will be saved automatically with timestamps

### Custom Timeouts
For slow scripts/transactions:
```bash
python tcode_screenshot.py --batch "slow_reports" --timeout 120
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/new-feature`
3. Commit changes: `git commit -am 'Add new feature'`
4. Push to branch: `git push origin feature/new-feature`
5. Submit a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- **Issues:** [GitHub Issues](https://github.com/yourusername/SAP_Automation/issues)
- **Documentation:** This README and inline code comments
- **Logs:** Check log files for detailed error information

## 🔄 Version History

- **v1.0.0** - Initial release with VBS execution engine
- **v1.1.0** - Added session management and improved logging
- **v1.2.0** - Enhanced security and batch processing support
- **v2.0.0** - Added Screenshot Mode with Word document reports
- **v2.2.0** - Screenshot Mode now runs VBS batch folders under `screenshot_batches/` and VBS Runner is organized under `tcode_export/`

---

**Note:** This framework requires proper SAP GUI scripting permissions. Ensure your IT team has enabled scripting on both client and server sides before use.
