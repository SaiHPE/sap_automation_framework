Set-StrictMode -Version Latest

function Ensure-Directory {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    if (-not (Test-Path -LiteralPath $Path)) {
        New-Item -ItemType Directory -Path $Path -Force | Out-Null
    }

    return (Resolve-Path -LiteralPath $Path).Path
}

function Get-ReleaseRepoRoot {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ScriptRoot
    )

    return (Resolve-Path (Join-Path $ScriptRoot "..\..")).Path
}

function Invoke-CheckedCommand {
    param(
        [Parameter(Mandatory = $true)]
        [string]$FilePath,

        [Parameter(Mandatory = $true)]
        [string[]]$ArgumentList,

        [int[]]$AllowedExitCodes = @(0),

        [string]$FriendlyName = $FilePath
    )

    $stdoutPath = [System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), [System.IO.Path]::GetRandomFileName())
    $stderrPath = [System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), [System.IO.Path]::GetRandomFileName())

    $previousPythonUtf8 = [System.Environment]::GetEnvironmentVariable("PYTHONUTF8", "Process")
    $previousPythonIoEncoding = [System.Environment]::GetEnvironmentVariable("PYTHONIOENCODING", "Process")
    $previousNoColor = [System.Environment]::GetEnvironmentVariable("NO_COLOR", "Process")

    [System.Environment]::SetEnvironmentVariable("PYTHONUTF8", "1", "Process")
    [System.Environment]::SetEnvironmentVariable("PYTHONIOENCODING", "utf-8", "Process")
    [System.Environment]::SetEnvironmentVariable("NO_COLOR", "1", "Process")

    try {
        $process = Start-Process `
            -FilePath $FilePath `
            -ArgumentList $ArgumentList `
            -NoNewWindow `
            -Wait `
            -PassThru `
            -RedirectStandardOutput $stdoutPath `
            -RedirectStandardError $stderrPath

        $stdout = if (Test-Path -LiteralPath $stdoutPath) { Get-Content -Path $stdoutPath } else { @() }
        $stderr = if (Test-Path -LiteralPath $stderrPath) { Get-Content -Path $stderrPath } else { @() }
        $output = @($stdout + $stderr) | Where-Object { $null -ne $_ }
        $exitCode = $process.ExitCode
    }
    finally {
        [System.Environment]::SetEnvironmentVariable("PYTHONUTF8", $previousPythonUtf8, "Process")
        [System.Environment]::SetEnvironmentVariable("PYTHONIOENCODING", $previousPythonIoEncoding, "Process")
        [System.Environment]::SetEnvironmentVariable("NO_COLOR", $previousNoColor, "Process")
        Remove-Item -LiteralPath $stdoutPath -Force -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath $stderrPath -Force -ErrorAction SilentlyContinue
    }

    if ($AllowedExitCodes -notcontains $exitCode) {
        $rendered = if ($output) { ($output | Out-String).Trim() } else { "<no output>" }
        throw "$FriendlyName failed with exit code $exitCode. Output: $rendered"
    }

    return [pscustomobject]@{
        Output   = $output
        ExitCode = $exitCode
    }
}

function Write-Utf8File {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,

        [Parameter(Mandatory = $true)]
        [AllowNull()]
        [object]$Content
    )

    $parent = Split-Path -Parent $Path
    if ($parent) {
        Ensure-Directory -Path $parent | Out-Null
    }

    Set-Content -Path $Path -Value $Content -Encoding utf8
}

function Copy-TemplateFile {
    param(
        [Parameter(Mandatory = $true)]
        [string]$SourcePath,

        [Parameter(Mandatory = $true)]
        [string]$DestinationPath
    )

    $destinationParent = Split-Path -Parent $DestinationPath
    if ($destinationParent) {
        Ensure-Directory -Path $destinationParent | Out-Null
    }

    Copy-Item -LiteralPath $SourcePath -Destination $DestinationPath -Force
}

function Get-PythonEnvironmentInfo {
    param(
        [Parameter(Mandatory = $true)]
        [string]$PythonExecutable
    )

    $pythonSnippet = @'
import json
import os
import sys

base_prefix = getattr(sys, "base_prefix", sys.prefix)
real_prefix = getattr(sys, "real_prefix", "")
is_virtualenv = bool(os.environ.get("VIRTUAL_ENV")) or sys.prefix != base_prefix or bool(real_prefix)

payload = {
    "python_executable": sys.executable,
    "sys_prefix": sys.prefix,
    "base_prefix": base_prefix,
    "real_prefix": real_prefix,
    "virtual_env": os.environ.get("VIRTUAL_ENV", ""),
    "is_virtualenv": is_virtualenv,
}

print(json.dumps(payload))
'@

    $scriptPath = [System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), ([System.IO.Path]::GetRandomFileName() + ".py"))

    try {
        Set-Content -Path $scriptPath -Value $pythonSnippet -Encoding utf8
        $result = Invoke-CheckedCommand -FilePath $PythonExecutable -ArgumentList @($scriptPath) -FriendlyName "python environment check"
    }
    finally {
        Remove-Item -LiteralPath $scriptPath -Force -ErrorAction SilentlyContinue
    }

    $json = ($result.Output | Out-String).Trim()
    if (-not $json) {
        throw "Python environment check returned no output."
    }

    return $json | ConvertFrom-Json
}

function Assert-IsolatedPythonEnvironment {
    param(
        [Parameter(Mandatory = $true)]
        [string]$PythonExecutable,

        [switch]$AllowNonIsolatedPython
    )

    $environmentInfo = Get-PythonEnvironmentInfo -PythonExecutable $PythonExecutable

    if (-not $environmentInfo.is_virtualenv -and -not $AllowNonIsolatedPython) {
        $currentExecutable = $environmentInfo.python_executable
        throw "Refusing to run against a non-isolated Python environment. Create and use a dedicated release virtual environment first, or pass -AllowNonIsolatedPython if you are intentionally doing a non-release dry run. Current executable: $currentExecutable"
    }

    return $environmentInfo
}

function Resolve-UvCommand {
    if ($env:UV_EXECUTABLE -and (Test-Path -LiteralPath $env:UV_EXECUTABLE)) {
        return [pscustomobject]@{
            FilePath     = $env:UV_EXECUTABLE
            ArgumentList = @()
        }
    }

    $uvCommand = Get-Command uv -ErrorAction SilentlyContinue
    if ($uvCommand) {
        return [pscustomobject]@{
            FilePath     = $uvCommand.Source
            ArgumentList = @()
        }
    }

    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCommand) {
        return [pscustomobject]@{
            FilePath     = $pythonCommand.Source
            ArgumentList = @("-m", "uv")
        }
    }

    throw "uv is not installed or not available on PATH. Install uv first."
}

function Invoke-UvCommand {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$ArgumentList,

        [int[]]$AllowedExitCodes = @(0),

        [string]$FriendlyName = "uv"
    )

    $uvCommand = Resolve-UvCommand
    return Invoke-CheckedCommand `
        -FilePath $uvCommand.FilePath `
        -ArgumentList ($uvCommand.ArgumentList + $ArgumentList) `
        -AllowedExitCodes $AllowedExitCodes `
        -FriendlyName $FriendlyName
}
