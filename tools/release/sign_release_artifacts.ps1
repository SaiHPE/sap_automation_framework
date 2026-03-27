param(
    [Parameter(Mandatory = $true)]
    [string[]]$ArtifactPaths,

    [string]$SignToolPath = "",

    [ValidateSet("auto", "signtool", "authenticode")]
    [string]$SigningMode = "auto",

    [string]$CertificateThumbprint = "",

    [string]$PfxPath = "",

    [string]$PfxPasswordEnvVar = "SIGNING_PFX_PASSWORD",

    [string]$CertificateStoreLocation = "Cert:\CurrentUser\My",

    [string]$DefaultCertificateSubject = "CN=SAP Automation Local Signing",

    [string]$TimestampUrl = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

. "$PSScriptRoot\Common.ps1"

if (-not $SignToolPath) {
    $SignToolPath = if ($env:SIGNTOOL_PATH) { $env:SIGNTOOL_PATH } else { "signtool.exe" }
}

$effectiveSigningMode = if ($env:SIGNING_MODE) { $env:SIGNING_MODE } else { $SigningMode }
$useThumbprint = -not [string]::IsNullOrWhiteSpace($CertificateThumbprint)
$usePfx = -not [string]::IsNullOrWhiteSpace($PfxPath)

function Resolve-SigningMode {
    param(
        [Parameter(Mandatory = $true)]
        [string]$RequestedMode,

        [Parameter(Mandatory = $true)]
        [string]$RequestedSignToolPath
    )

    if ($RequestedMode -eq "auto") {
        $signToolCommand = Get-Command $RequestedSignToolPath -ErrorAction SilentlyContinue
        if ($signToolCommand) {
            return [pscustomobject]@{
                Mode         = "signtool"
                SignToolPath = $signToolCommand.Source
            }
        }

        if (Get-Command Set-AuthenticodeSignature -ErrorAction SilentlyContinue) {
            return [pscustomobject]@{
                Mode         = "authenticode"
                SignToolPath = ""
            }
        }

        throw "Could not find SignTool or Set-AuthenticodeSignature. Install one of them or set -SigningMode explicitly."
    }

    if ($RequestedMode -eq "signtool") {
        $signToolCommand = Get-Command $RequestedSignToolPath -ErrorAction SilentlyContinue
        if (-not $signToolCommand) {
            throw "SignTool was requested but '$RequestedSignToolPath' was not found."
        }

        return [pscustomobject]@{
            Mode         = "signtool"
            SignToolPath = $signToolCommand.Source
        }
    }

    if (-not (Get-Command Set-AuthenticodeSignature -ErrorAction SilentlyContinue)) {
        throw "Authenticode signing was requested but Set-AuthenticodeSignature is not available in this PowerShell session."
    }

    return [pscustomobject]@{
        Mode         = "authenticode"
        SignToolPath = ""
    }
}

function Get-SigningCertificate {
    param(
        [bool]$UseThumbprint,
        [bool]$UsePfx,
        [string]$Thumbprint,
        [string]$StoreLocation,
        [string]$PfxFilePath,
        [string]$PasswordEnvVar
    )

    if ($UseThumbprint) {
        $normalizedThumbprint = ($Thumbprint -replace "\s+", "").ToUpperInvariant()
        $certificate = Get-ChildItem -Path $StoreLocation | Where-Object {
            $_.Thumbprint.ToUpperInvariant() -eq $normalizedThumbprint
        } | Select-Object -First 1

        if (-not $certificate) {
            throw "Signing certificate with thumbprint $normalizedThumbprint was not found in $StoreLocation."
        }

        return $certificate
    }

    if (-not $UsePfx) {
        $defaultCertificate = Get-ChildItem -Path $StoreLocation | Where-Object {
            $_.Subject -eq $DefaultCertificateSubject
        } | Sort-Object NotAfter -Descending | Select-Object -First 1

        if (-not $defaultCertificate) {
            throw "No signing certificate was provided, and the default local certificate '$DefaultCertificateSubject' was not found in $StoreLocation."
        }

        return $defaultCertificate
    }

    if (-not (Test-Path -LiteralPath $PfxFilePath)) {
        throw "PFX file not found: $PfxFilePath"
    }

    $pfxPassword = [System.Environment]::GetEnvironmentVariable($PasswordEnvVar, "Process")
    $keyFlags = [System.Security.Cryptography.X509Certificates.X509KeyStorageFlags]::Exportable -bor `
        [System.Security.Cryptography.X509Certificates.X509KeyStorageFlags]::PersistKeySet

    if ($pfxPassword) {
        return New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($PfxFilePath, $pfxPassword, $keyFlags)
    }

    return New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($PfxFilePath, $null, $keyFlags)
}

function Invoke-SignToolSigning {
    param(
        [string]$ResolvedSignToolPath,
        [string]$ArtifactPath
    )

    $arguments = @("sign", "/fd", "SHA256", "/td", "SHA256", "/tr", $TimestampUrl)

    if ($useThumbprint) {
        $arguments += @("/sha1", $CertificateThumbprint)
    }
    elseif (-not $usePfx) {
        $defaultThumbprint = $signingCertificate.Thumbprint
        $arguments += @("/sha1", $defaultThumbprint)
    }
    else {
        $arguments += @("/f", $PfxPath)
        $pfxPassword = [System.Environment]::GetEnvironmentVariable($PfxPasswordEnvVar, "Process")
        if ($pfxPassword) {
            $arguments += @("/p", $pfxPassword)
        }
    }

    $arguments += $ArtifactPath

    Invoke-CheckedCommand -FilePath $ResolvedSignToolPath -ArgumentList $arguments -FriendlyName "sign artifact" | Out-Null
    Invoke-CheckedCommand -FilePath $ResolvedSignToolPath -ArgumentList @("verify", "/pa", $ArtifactPath) -FriendlyName "verify signed artifact" | Out-Null
}

function Invoke-AuthenticodeSigning {
    param(
        [System.Security.Cryptography.X509Certificates.X509Certificate2]$Certificate,
        [string]$ArtifactPath
    )

    $signatureParameters = @{
        FilePath      = $ArtifactPath
        Certificate   = $Certificate
        HashAlgorithm = "SHA256"
        Force         = $true
    }

    if ($TimestampUrl) {
        $signatureParameters["TimestampServer"] = $TimestampUrl
    }

    $result = Set-AuthenticodeSignature @signatureParameters
    if ($result.Status -ne "Valid") {
        throw "Authenticode signing returned status '$($result.Status)' for $ArtifactPath. $($result.StatusMessage)"
    }

    $verification = Get-AuthenticodeSignature -FilePath $ArtifactPath
    if ($verification.Status -ne "Valid") {
        throw "Authenticode verification returned status '$($verification.Status)' for $ArtifactPath. $($verification.StatusMessage)"
    }
}

$resolvedSigningMode = Resolve-SigningMode -RequestedMode $effectiveSigningMode -RequestedSignToolPath $SignToolPath
$signingCertificate = $null
if ($resolvedSigningMode.Mode -eq "authenticode" -or -not $usePfx) {
    $signingCertificate = Get-SigningCertificate `
        -UseThumbprint $useThumbprint `
        -UsePfx $usePfx `
        -Thumbprint $CertificateThumbprint `
        -StoreLocation $CertificateStoreLocation `
        -PfxFilePath $PfxPath `
        -PasswordEnvVar $PfxPasswordEnvVar
}

foreach ($artifactPath in $ArtifactPaths) {
    if (-not (Test-Path -LiteralPath $artifactPath)) {
        throw "Artifact not found for signing: $artifactPath"
    }

    if ($resolvedSigningMode.Mode -eq "signtool") {
        Invoke-SignToolSigning -ResolvedSignToolPath $resolvedSigningMode.SignToolPath -ArtifactPath $artifactPath
    }
    else {
        Invoke-AuthenticodeSigning -Certificate $signingCertificate -ArtifactPath $artifactPath
    }
}

Write-Host "Signed artifacts:"
$modeLabel = if ($resolvedSigningMode.Mode -eq "signtool") { $resolvedSigningMode.SignToolPath } else { "Set-AuthenticodeSignature" }
Write-Host "  Mode: $modeLabel"
$ArtifactPaths | ForEach-Object { Write-Host "  $_" }
