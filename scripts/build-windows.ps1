# Build the Windows installer from the working tree, on Windows (PyInstaller builds for the system it runs on):
#   powershell -ExecutionPolicy Bypass -File scripts\build-windows.ps1   -> dist\trailhead-<version>-setup.exe
# Needs uv and Inno Setup 6 (winget install JRSoftware.InnoSetup). The GitHub workflow runs the same script.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

$version = uv run --no-project python -c "import tomllib; print(tomllib.load(open('pyproject.toml', 'rb'))['project']['version'])"
if ($LASTEXITCODE -ne 0) { throw "Could not read the version from pyproject.toml" }

# The app and its locked dependencies, without the dev tools; PyInstaller only for the build.
uv sync --frozen --no-dev --python 3.13
if ($LASTEXITCODE -ne 0) { throw "uv sync failed" }
uv run --frozen --no-dev --with pyinstaller pyinstaller packaging\pyinstaller\trailhead.spec --noconfirm --clean
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$iscc = (Get-Command iscc.exe -ErrorAction SilentlyContinue).Source
if (-not $iscc) {
    $iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
              "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $iscc) { throw "Inno Setup 6 not found: winget install JRSoftware.InnoSetup" }
& $iscc /Qp "/DAppVersion=$version" packaging\windows\trailhead.iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }

Write-Host "Installer: dist\trailhead-$version-setup.exe"
