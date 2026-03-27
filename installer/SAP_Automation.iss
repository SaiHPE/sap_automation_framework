#define AppName "SAP Automation"
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\\dist"
#endif
#ifndef OutputDir
  #define OutputDir "..\\dist\\installer"
#endif
#ifndef OutputBaseFilename
  #define OutputBaseFilename "SAP_Automation-setup"
#endif

[Setup]
AppId={{0ED6B7A2-4C72-4B43-BA9B-7D699FD2A714}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=SAP Automation
DefaultDirName={autopf64}\SAP Automation
DefaultGroupName=SAP Automation
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
Compression=lzma
SolidCompression=yes
WizardStyle=modern
OutputDir={#OutputDir}
OutputBaseFilename={#OutputBaseFilename}
UninstallDisplayIcon={app}\SAP_Automation.exe

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "{#SourceDir}\SAP_Automation.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourceDir}\SAP_Automation_KeyringSmoke.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourceDir}\SHA256SUMS.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\SAP Automation"; Filename: "{app}\SAP_Automation.exe"
Name: "{autodesktop}\SAP Automation"; Filename: "{app}\SAP_Automation.exe"; Tasks: desktopicon
