# PyInstaller spec — the Windows one-folder build and the macOS app bundle (also works on Linux for a smoke test).
#   uv run --with pyinstaller pyinstaller packaging/pyinstaller/trailhead.spec --noconfirm
# Output: dist/Trailhead/Trailhead(.exe); on macOS also dist/Trailhead.app (scripts/build-macos.sh makes its icon first).
# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve().parents[1]  # noqa: F821 - SPECPATH is injected by PyInstaller
PKG = ROOT / "src" / "trailhead"

datas = [
    (str(PKG / "ui" / "theme" / "fonts"), "trailhead/ui/theme/fonts"),
    (str(PKG / "ui" / "theme" / "icons"), "trailhead/ui/theme/icons"),
    (str(PKG / "ui" / "theme" / "app-icon.svg"), "trailhead/ui/theme"),
    (str(PKG / "ui" / "theme" / "brand-mark.svg"), "trailhead/ui/theme"),
    (str(PKG / "data" / "migrations"), "trailhead/data/migrations"),
]
datas += collect_data_files("desktop_notifier")
datas += collect_data_files("yfinance")
hiddenimports = collect_submodules("trailhead") + collect_submodules(
    "pyqtgraph", filter=lambda n: not any(x in n for x in ("opengl", "jupyter", "examples", "canvas", "flowchart")))
QT_EXCLUDES = [f"PySide6.{m}" for m in (
    "QtWebEngineCore", "QtWebEngineWidgets", "QtWebEngineQuick", "QtWebChannel", "QtWebSockets", "QtQml", "QtQuick",
    "QtQuick3D", "QtQuickWidgets", "Qt3DCore", "Qt3DRender", "Qt3DExtras", "Qt3DInput", "Qt3DLogic", "Qt3DAnimation",
    "QtMultimedia", "QtMultimediaWidgets", "QtCharts", "QtDataVisualization", "QtGraphs", "QtPdf", "QtPdfWidgets",
    "QtBluetooth", "QtNfc", "QtPositioning", "QtLocation", "QtSensors", "QtSerialPort", "QtSql", "QtTest",
    "QtDesigner", "QtHelp", "QtScxml", "QtRemoteObjects", "QtSpatialAudio", "QtTextToSpeech", "QtHttpServer")]
if sys.platform == "win32":
    hiddenimports += collect_submodules("winrt")
elif sys.platform == "darwin":
    hiddenimports += collect_submodules("rubicon")  # desktop-notifier's bridge to UNUserNotificationCenter
else:
    hiddenimports += collect_submodules("dbus_fast")

a = Analysis(  # noqa: F821
    [str(ROOT / "packaging" / "pyinstaller" / "launcher.py")],
    pathex=[str(ROOT / "src")],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "matplotlib", "IPython", "PyQt5", "PyQt6", "PySide2", "pytest", "pyqtgraph.examples",
              "pyqtgraph.opengl", "pyqtgraph.jupyter", *QT_EXCLUDES],
    noarchive=False,
)
pyz = PYZ(a.pure)  # noqa: F821
icon = str(ROOT / "packaging" / "icons" / "trailhead.ico") if sys.platform == "win32" else None
APP_ID = "io.github.eds_austin.Trailhead"
COPYRIGHT = "Copyright \u00a9 2026 Eric Stager. GPL-3.0-or-later."


def project_version() -> str:
    import tomllib

    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


def version_file() -> str:
    """The .exe's version details (Properties > Details, and the name Task Manager shows), from pyproject.toml."""
    version = project_version()
    numbers = (*(int(n) for n in version.split(".")[:3]), 0)
    strings = {
        "CompanyName": "Eric Stager",
        "FileDescription": "Trailhead",
        "FileVersion": version,
        "InternalName": "Trailhead",
        "LegalCopyright": COPYRIGHT,
        "OriginalFilename": "Trailhead.exe",
        "ProductName": "Trailhead",
        "ProductVersion": version,
    }
    entries = ",\n".join(f"        StringStruct({k!r}, {v!r})" for k, v in strings.items())
    text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1,
                    subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
{entries}
    ])]),
    VarFileInfo([VarStruct('Translation', [0x0409, 1200])])
  ]
)
"""
    path = Path(workpath) / "version_info.txt"  # noqa: F821 - workpath is injected by PyInstaller
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return str(path)



exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Trailhead",
    console=False,
    icon=icon,
    version=version_file() if sys.platform == "win32" else None,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Trailhead")  # noqa: F821

if sys.platform == "darwin":
    mac_icon = ROOT / "build" / "macos" / "Trailhead.icns"  # from scripts/build-macos.sh
    app = BUNDLE(  # noqa: F821
        coll,
        name="Trailhead.app",
        icon=str(mac_icon) if mac_icon.exists() else None,
        bundle_identifier=APP_ID,
        version=project_version(),
        info_plist={
            "CFBundleName": "Trailhead",
            "CFBundleDisplayName": "Trailhead",
            "CFBundleVersion": project_version(),
            "NSHumanReadableCopyright": COPYRIGHT,
            "LSApplicationCategoryType": "public.app-category.finance",
            "LSMinimumSystemVersion": "14.0",  # PySide6 6.12's wheels need Sonoma
            "NSHighResolutionCapable": True,
        },
    )
