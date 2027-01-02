# Test the Windows installer, on Windows: install it, start Trailhead on demo data, uninstall it.
#   powershell -ExecutionPolicy Bypass -File scripts\test-windows.ps1             tests dist\trailhead-<version>-setup.exe
#   powershell -ExecutionPolicy Bypass -File scripts\test-windows.ps1 -Upgrade    when Trailhead is already installed
#   ... -Setup C:\path\to\trailhead-0.1.6-setup.exe                               tests another installer
# Build the installer first (scripts\build-windows.ps1). Needs uv. The GitHub workflow runs the same script.
#
# Windows allows one installed Trailhead per user. If you already have one, the script stops, unless you pass -Upgrade:
# then it installs over it and leaves the new version installed. Your portfolios and backups are never opened, and the
# script checks that they haven't changed.
param([string]$Setup, [switch]$Upgrade)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

$app = "$env:LOCALAPPDATA\Programs\Trailhead"
$shortcut = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Trailhead.lnk"
$uninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{DCE8D3A8-DFFB-4185-975B-642C23BAEB1F}_is1"
$cache = "$env:LOCALAPPDATA\Trailhead\Cache"
$userData = @("$env:LOCALAPPDATA\Trailhead", (Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Trailhead Backups"))

function Get-UserData {
    # Every file with its size and time. Not the cache, which is disposable.
    $files = foreach ($folder in $userData) {
        if (Test-Path $folder) {
            Get-ChildItem $folder -Recurse -File -Force | Where-Object { -not $_.FullName.StartsWith("$cache\") } |
                ForEach-Object { "$($_.FullName)|$($_.Length)|$($_.LastWriteTimeUtc.Ticks)" }
        }
    }
    return (@($files) | Sort-Object) -join "`n"
}

function Uninstall-Trailhead {
    $p = Start-Process "$app\unins000.exe" -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART" -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "Uninstaller exited with $($p.ExitCode)" }
    # The uninstaller finishes from a temporary copy of itself.
    for ($i = 0; $i -lt 30 -and (Test-Path "$app\Trailhead.exe"); $i++) { Start-Sleep -Seconds 1 }
}

$version = uv run --no-project python -c "import tomllib; print(tomllib.load(open('pyproject.toml', 'rb'))['project']['version'])"
if ($LASTEXITCODE -ne 0) { throw "Could not read the version from pyproject.toml" }
if (-not $Setup) { $Setup = "dist\trailhead-$version-setup.exe" }
if (-not (Test-Path $Setup)) { throw "$Setup not found. Build it first: scripts\build-windows.ps1" }
$Setup = (Resolve-Path $Setup).Path

if (Get-Process Trailhead -ErrorAction SilentlyContinue) { throw "Trailhead is running. Close it, then run this again." }
$installed = (Test-Path $uninstallKey) -or (Test-Path "$app\Trailhead.exe")
if ($installed) {
    $location = (Get-ItemProperty $uninstallKey -ErrorAction SilentlyContinue).InstallLocation
    if ($location) { $app = $location.TrimEnd("\") }
    if (-not $Upgrade) {
        throw "Trailhead is already installed in $app. To install this version over it and keep it, add -Upgrade."
    }
}

$work = Join-Path ([IO.Path]::GetTempPath()) "trailhead-test-$([Guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory $work | Out-Null
$before = Get-UserData
$cleanUp = $false
try {
    Write-Host "Installing $Setup"
    $cleanUp = -not $installed
    $p = Start-Process $Setup -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART" -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "Installer exited with $($p.ExitCode)" }
    if (-not (Test-Path "$app\Trailhead.exe")) { throw "Not installed in $app" }
    if (-not (Test-Path $shortcut)) { throw "No Start menu entry" }
    foreach ($file in @("$app\Trailhead.exe", $Setup)) {
        $info = (Get-Item $file).VersionInfo
        $info | Format-List ProductName, ProductVersion, FileVersion, FileDescription, CompanyName, LegalCopyright | Out-Host
        if ("$($info.ProductName)".Trim() -ne "Trailhead" -or "$($info.ProductVersion)".Trim() -ne $version) {  # Inno pads them with spaces
            throw "$file has version details '$($info.ProductName)' '$($info.ProductVersion)', expected Trailhead $version"
        }
    }

    # The demo profile's data, not tools\sample_data.py: with that, closing Trailhead saves a backup of the made-up
    # data in the real backup folder, which can push out the oldest real one.
    $db = Join-Path $work "demo.db"
    uv run --frozen --no-dev python -c "import sys; from pathlib import Path; from trailhead.demo import build_demo_profile; build_demo_profile(Path(sys.argv[1]))" $db
    if ($LASTEXITCODE -ne 0) { throw "Could not make the demo data" }

    Write-Host "Starting Trailhead on demo data; it closes by itself after 15 seconds"
    # An unhandled error in a windowed build opens a message box and never exits, hence the time limit.
    $p = Start-Process "$app\Trailhead.exe" -ArgumentList "--db", "`"$db`"", "--quit-after", "15" -PassThru
    $null = $p.Handle  # without this, ExitCode stays empty
    if (-not $p.WaitForExit(180000)) { Stop-Process -Id $p.Id -Force; throw "Trailhead did not quit by itself" }
    if ($p.ExitCode -ne 0) { throw "Trailhead exited with $($p.ExitCode)" }

    if (-not $installed) {
        Write-Host "Uninstalling"
        $cleanUp = $false
        Uninstall-Trailhead
        if (Test-Path "$app\Trailhead.exe") { throw "Uninstall left the program in $app" }
        if (Test-Path $shortcut) { throw "Uninstall left the Start menu entry" }
    }
    if ((Get-UserData) -ne $before) { throw "Files in $($userData -join ' or ') changed during the test" }
}
finally {
    if ($cleanUp -and (Test-Path "$app\unins000.exe")) {
        Write-Host "Removing the test installation"
        Uninstall-Trailhead
    }
    Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
}

if ($installed) { Write-Host "Passed. Trailhead $version is now installed in $app" }
else { Write-Host "Passed. Trailhead $version installs, starts and uninstalls" }
