; Inno Setup script: wraps the PyInstaller one-folder build (dist\Trailhead) in a per-user installer.
;   iscc /DAppVersion=0.1.0 packaging\windows\trailhead.iss   -> dist\trailhead-0.1.0-setup.exe
; scripts\build-windows.ps1 runs PyInstaller and then this.
;
; Per-user: installs to %LOCALAPPDATA%\Programs\Trailhead with no administrator prompt. The portfolio data lives
; elsewhere (%LOCALAPPDATA%\Trailhead, backups in Documents\Trailhead Backups); the uninstaller leaves it alone.

#ifndef AppVersion
  #error Pass the version: iscc /DAppVersion=x.y.z
#endif
#define AppId "io.github.eds_austin.Trailhead"

[Setup]
; Never change AppId: Windows uses it to recognise upgrades and the uninstaller.
AppId={{DCE8D3A8-DFFB-4185-975B-642C23BAEB1F}
AppName=Trailhead
AppVersion={#AppVersion}
AppVerName=Trailhead {#AppVersion}
AppPublisher=Eric Stager
AppPublisherURL=https://ericstager.com/trailhead/
AppSupportURL=https://github.com/eds-austin/trailhead/issues
AppUpdatesURL=https://github.com/eds-austin/trailhead/releases
VersionInfoVersion={#AppVersion}
VersionInfoTextVersion={#AppVersion}
VersionInfoProductTextVersion={#AppVersion}
AppCopyright=Copyright (C) 2026 Eric Stager. GPL-3.0-or-later.
DefaultDirName={autopf}\Trailhead
DefaultGroupName=Trailhead
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
SourceDir=..\..
OutputDir=dist
OutputBaseFilename=trailhead-{#AppVersion}-setup
SetupIconFile=packaging\icons\trailhead.ico
UninstallDisplayIcon={app}\Trailhead.exe
UninstallDisplayName=Trailhead
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
; An upgrade asks a running Trailhead to close first, so its files can be replaced.
CloseApplications=yes
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; An upgrade replaces the whole program folder, so files dropped by a newer PyInstaller or Qt don't linger.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\Trailhead\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion

[Icons]
; The same AppUserModelID the app sets on itself, so the taskbar keeps the pinned shortcut and the window together.
Name: "{autoprograms}\Trailhead"; Filename: "{app}\Trailhead.exe"; AppUserModelID: "{#AppId}"
Name: "{autodesktop}\Trailhead"; Filename: "{app}\Trailhead.exe"; AppUserModelID: "{#AppId}"; Tasks: desktopicon

[Registry]
; Notifications register their sender here (desktop-notifier, on first use); remove it with the app.
Root: HKCU; Subkey: "Software\Classes\AppUserModelId\Trailhead"; Flags: uninsdeletekey dontcreatekey

[UninstallDelete]
; Only the disposable cache. Portfolios, settings and backups stay.
Type: filesandordirs; Name: "{localappdata}\Trailhead\Cache"

[Run]
Filename: "{app}\Trailhead.exe"; Description: "{cm:LaunchProgram,Trailhead}"; Flags: nowait postinstall skipifsilent
