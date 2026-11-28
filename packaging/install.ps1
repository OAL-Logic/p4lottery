<#
.SYNOPSIS
    Cross-platform installer for the standalone p4lottery CLI on Windows.

.DESCRIPTION
    Downloads the p4lottery Windows x86_64 release archive and SHA256SUMS.txt
    from GitHub Releases, verifies the SHA256 checksum, extracts the --onedir
    bundle into the target installation directory, updates the user PATH
    idempotently, and verifies that p4lottery.exe runs cleanly.

.PARAMETER Uninstall
    Remove the p4lottery installation directory and remove it from the user PATH.

.PARAMETER Version
    Specific GitHub release tag to install (defaults to $env:P4LOTTERY_VERSION or "latest").

.EXAMPLE
    irm https://raw.githubusercontent.com/OAL-Logic/p4lottery/main/packaging/install.ps1 | iex

.EXAMPLE
    .\install.ps1 -Uninstall
#>

[CmdletBinding()]
param(
    [switch]$Uninstall,
    [string]$Version = ''
)

$ErrorActionPreference = 'Stop'

# Ensure TLS 1.2 on Windows PowerShell 5.1
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch {
    # Ignore on newer .NET runtimes where TLS is managed by the OS
}

$DefaultRepo = 'OAL-Logic/p4lottery'
$Repo = if ($env:P4LOTTERY_REPO) { $env:P4LOTTERY_REPO } else { $DefaultRepo }
$TargetVersion = if ($Version) {
    $Version
} elseif ($env:P4LOTTERY_VERSION) {
    $env:P4LOTTERY_VERSION
} else {
    'latest'
}
$InstallDir = if ($env:P4LOTTERY_INSTALL_DIR) {
    $env:P4LOTTERY_INSTALL_DIR
} else {
    Join-Path $env:LOCALAPPDATA 'p4lottery'
}
$BaseUrl = $env:P4LOTTERY_BASE_URL
$AssetName = 'p4lottery-windows-x86_64.zip'
$ChecksumsFile = 'SHA256SUMS.txt'

function Write-Log {
    param([string]$Message)
    Write-Host "[p4lottery] $Message"
}

function Normalize-PathEntry {
    param([string]$Entry)
    return $Entry.Trim().TrimEnd('\', '/').ToLowerInvariant()
}

function Add-ToUserPath {
    param([string]$DirPath)

    $normalizedTarget = Normalize-PathEntry $DirPath
    $currentUserPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $entries = @()
    if (-not [string]::IsNullOrWhiteSpace($currentUserPath)) {
        $entries = $currentUserPath -split ';' | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    }

    $alreadyPresent = $false
    foreach ($entry in $entries) {
        if ((Normalize-PathEntry $entry) -eq $normalizedTarget) {
            $alreadyPresent = $true
            break
        }
    }

    if (-not $alreadyPresent) {
        $newEntries = @($entries) + @($DirPath)
        $newUserPath = $newEntries -join ';'
        [Environment]::SetEnvironmentVariable('Path', $newUserPath, 'User')
        Write-Log "Added '$DirPath' to user PATH."
    } else {
        Write-Log "'$DirPath' is already present in user PATH."
    }

    # Also update current session PATH idempotently
    $sessionEntries = @()
    if (-not [string]::IsNullOrWhiteSpace($env:Path)) {
        $sessionEntries = $env:Path -split ';' | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    }
    $inSession = $false
    foreach ($entry in $sessionEntries) {
        if ((Normalize-PathEntry $entry) -eq $normalizedTarget) {
            $inSession = $true
            break
        }
    }
    if (-not $inSession) {
        $env:Path = (@($sessionEntries) + @($DirPath)) -join ';'
    }
}

function Remove-FromUserPath {
    param([string]$DirPath)

    $normalizedTarget = Normalize-PathEntry $DirPath
    $currentUserPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    if (-not [string]::IsNullOrWhiteSpace($currentUserPath)) {
        $entries = $currentUserPath -split ';' | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
        $filtered = @($entries | Where-Object { (Normalize-PathEntry $_) -ne $normalizedTarget })
        if ($filtered.Count -ne $entries.Count) {
            [Environment]::SetEnvironmentVariable('Path', ($filtered -join ';'), 'User')
            Write-Log "Removed '$DirPath' from user PATH."
        }
    }

    if (-not [string]::IsNullOrWhiteSpace($env:Path)) {
        $sessionEntries = $env:Path -split ';' | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
        $filteredSession = @($sessionEntries | Where-Object { (Normalize-PathEntry $_) -ne $normalizedTarget })
        $env:Path = $filteredSession -join ';'
    }
}

function Invoke-DownloadFile {
    param(
        [string]$Uri,
        [string]$OutFile
    )

    if ($PSVersionTable.PSVersion.Major -lt 6) {
        Invoke-WebRequest -Uri $Uri -OutFile $OutFile -UseBasicParsing
    } else {
        Invoke-WebRequest -Uri $Uri -OutFile $OutFile
    }
}

function Test-Sha256Checksum {
    param(
        [string]$ArchivePath,
        [string]$ChecksumsPath,
        [string]$ExpectedAssetName
    )

    $expectedHash = $null
    foreach ($line in (Get-Content -LiteralPath $ChecksumsPath)) {
        if ($line -match '^\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*$') {
            $candidateHash = $Matches[1].ToLowerInvariant()
            $candidateFile = $Matches[2].Trim()
            if ($candidateFile -eq $ExpectedAssetName) {
                $expectedHash = $candidateHash
                break
            }
        }
    }

    if (-not $expectedHash) {
        throw "Checksum entry for '$ExpectedAssetName' not found in $ChecksumsFile."
    }

    $actualHash = (Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actualHash -ne $expectedHash) {
        throw "SHA256 checksum mismatch for $ExpectedAssetName! Expected: $expectedHash, Got: $actualHash"
    }

    Write-Log "SHA256 checksum verified ($actualHash)."
}

function Expand-P4Zip {
    param(
        [string]$ZipPath,
        [string]$DestDir
    )

    if (-not (Test-Path -LiteralPath $DestDir)) {
        New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
    }

    $tarCmd = Get-Command tar.exe -ErrorAction SilentlyContinue
    if ($tarCmd) {
        & $tarCmd.Source -xf $ZipPath -C $DestDir
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to extract '$ZipPath' using tar.exe (exit code $LASTEXITCODE)."
        }
        return
    }

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::ExtractToDirectory($ZipPath, $DestDir)
}

function Invoke-Uninstall {
    $removed = $false

    if (Test-Path -LiteralPath $InstallDir) {
        Remove-Item -LiteralPath $InstallDir -Recurse -Force
        Write-Log "Removed installation directory: $InstallDir"
        $removed = $true
    }

    Remove-FromUserPath -DirPath $InstallDir

    if ($removed) {
        Write-Log 'p4lottery has been uninstalled.'
    } else {
        Write-Log "Nothing to uninstall (p4lottery was not found at $InstallDir)."
    }
}

function Invoke-Install {
    if ($BaseUrl) {
        $downloadBase = $BaseUrl.TrimEnd('/')
    } elseif ($TargetVersion -eq 'latest') {
        $downloadBase = "https://github.com/$Repo/releases/latest/download"
    } else {
        $downloadBase = "https://github.com/$Repo/releases/download/$TargetVersion"
    }

    $archiveUrl = "$downloadBase/$AssetName"
    $checksumsUrl = "$downloadBase/$ChecksumsFile"

    $tempRoot = if ($env:TEMP) { $env:TEMP } else { [System.IO.Path]::GetTempPath() }
    $tempDir = Join-Path $tempRoot ("p4l-" + [System.Guid]::NewGuid().ToString('N').Substring(0, 8))
    New-Item -ItemType Directory -Path $tempDir -Force | Out-Null

    try {
        $archivePath = Join-Path $tempDir $AssetName
        $checksumsPath = Join-Path $tempDir $ChecksumsFile
        $extractDir = Join-Path $tempDir 'x'

        Write-Log "Downloading $AssetName from $downloadBase..."
        Invoke-DownloadFile -Uri $archiveUrl -OutFile $archivePath
        Invoke-DownloadFile -Uri $checksumsUrl -OutFile $checksumsPath

        Test-Sha256Checksum -ArchivePath $archivePath -ChecksumsPath $checksumsPath -ExpectedAssetName $AssetName

        Write-Log 'Extracting archive...'
        Expand-P4Zip -ZipPath $archivePath -DestDir $extractDir

        $extractedBundle = Join-Path $extractDir 'p4lottery'
        $extractedExe = Join-Path $extractedBundle 'p4lottery.exe'
        if (-not (Test-Path -LiteralPath $extractedExe)) {
            if (Test-Path -LiteralPath $extractedBundle) {
                throw (
                    "Extracted folder '$extractedBundle' is missing 'p4lottery.exe'. " +
                    "Windows Defender or antivirus software may have quarantined the unsigned PyInstaller executable. " +
                    "Check Windows Security -> Protection history to restore/allow it, or install via 'uv tool install p4lottery' / 'pip install p4lottery'."
                )
            }
            throw (
                "Expected 'p4lottery\p4lottery.exe' after extracting $AssetName, but it was not found. " +
                "Windows Defender or antivirus software may have blocked or quarantined the unsigned PyInstaller executable. " +
                "Check Windows Security -> Protection history, or install via 'uv tool install p4lottery' / 'pip install p4lottery'."
            )
        }

        $installParent = Split-Path -Parent $InstallDir
        if ($installParent -and -not (Test-Path -LiteralPath $installParent)) {
            New-Item -ItemType Directory -Path $installParent -Force | Out-Null
        }

        $backupDir = "$InstallDir.bak.$([System.Guid]::NewGuid().ToString('N'))"
        $hadExisting = Test-Path -LiteralPath $InstallDir
        if ($hadExisting) {
            Move-Item -LiteralPath $InstallDir -Destination $backupDir
        }

        try {
            Move-Item -LiteralPath $extractedBundle -Destination $InstallDir
        } catch {
            if ($hadExisting -and (Test-Path -LiteralPath $backupDir)) {
                Move-Item -LiteralPath $backupDir -Destination $InstallDir -ErrorAction SilentlyContinue
            }
            throw
        }

        if ($hadExisting -and (Test-Path -LiteralPath $backupDir)) {
            Remove-Item -LiteralPath $backupDir -Recurse -Force -ErrorAction SilentlyContinue
        }

        Add-ToUserPath -DirPath $InstallDir

        $installedExe = Join-Path $InstallDir 'p4lottery.exe'
        Write-Log 'Verifying installed binary...'
        & $installedExe --help | Out-Null
        if ($LASTEXITCODE -ne 0) {
            throw "Verification failed: '$installedExe --help' exited with code $LASTEXITCODE."
        }

        Write-Log "Successfully installed p4lottery to $InstallDir"
        Write-Log "Run 'p4lottery --help' to get started (open a new terminal if PATH was just updated)."
    } finally {
        if (Test-Path -LiteralPath $tempDir) {
            Remove-Item -LiteralPath $tempDir -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

if ($Uninstall) {
    Invoke-Uninstall
} else {
    Invoke-Install
}
