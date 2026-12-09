"""Render the app icon PNGs and the Windows .ico from the SVG sources in packaging/icons/src.

    uv run python packaging/icons/render_icons.py
    uv run python packaging/icons/render_icons.py --iconset build/Trailhead.iconset   # macOS, for iconutil

Each size uses the variant drawn for it: 16 and 32 drop the end dot and thicken the lines, 48 drops
the dashes, 64 and up use the full mark. The scalable icon and the in-app icon are src/full.svg.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

HERE = Path(__file__).parent
SRC = HERE / "src"
ROOT = HERE.parent.parent
APP_ID = "io.github.eds_austin.Trailhead"
SIZES = (16, 32, 48, 64, 128, 256, 512)


def source_for(size: int) -> Path:
    if size <= 16:
        return SRC / "16.svg"
    if size <= 32:
        return SRC / "32.svg"
    if size <= 48:
        return SRC / "48.svg"
    return SRC / "full.svg"


def render(svg: Path, size: int, margin: float = 0.0) -> QImage:
    renderer = QSvgRenderer(QByteArray(svg.read_bytes()))
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    inset = size * margin
    renderer.render(p, QRectF(inset, inset, size - 2 * inset, size - 2 * inset))
    p.end()
    return img


# Apple's icon grid: the artwork is 824 px on a 1024 px canvas, so a full-bleed icon would look oversized in the Dock.
MAC_MARGIN = 100 / 1024
MAC_ICONSET = {f"icon_{pt}x{pt}{'@2x' if scale == 2 else ''}.png": pt * scale
               for pt in (16, 32, 128, 256, 512) for scale in (1, 2)}


def write_iconset(folder: Path) -> None:
    """The PNGs `iconutil -c icns` turns into the macOS app icon; each pixel size uses its own variant."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, px in MAC_ICONSET.items():
        # Judge the variant by the drawn size, which the margin makes smaller than the canvas.
        drawn = round(px * (1 - 2 * MAC_MARGIN))
        if not render(source_for(drawn), px, MAC_MARGIN).save(str(folder / name)):
            raise OSError(f"Could not write {folder / name}")


def main() -> int:
    _app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    if len(sys.argv) == 3 and sys.argv[1] == "--iconset":
        write_iconset(Path(sys.argv[2]))
        return 0
    for size in SIZES:
        render(source_for(size), size).save(str(HERE / f"{size}.png"))
    # Windows .ico: ImageMagick packs the hand-tuned small sizes; Qt's ico writer stores one image only.
    ico = HERE / "trailhead.ico"
    magick = shutil.which("magick")
    if magick:
        subprocess.run([magick, *(str(HERE / f"{s}.png") for s in (16, 32, 48, 256)), str(ico)], check=True)
    else:
        render(source_for(256), 256).save(str(ico), "ICO")
    shutil.copyfile(SRC / "full.svg", HERE / f"{APP_ID}.svg")
    shutil.copyfile(SRC / "full.svg", ROOT / "src" / "trailhead" / "ui" / "theme" / "app-icon.svg")
    shutil.copyfile(SRC / "mark-small.svg", ROOT / "src" / "trailhead" / "ui" / "theme" / "brand-mark.svg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
