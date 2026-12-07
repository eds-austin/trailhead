#!/usr/bin/env bash
# Build the macOS app and disk image from the working tree, on a Mac (PyInstaller builds for the system it runs on):
#   scripts/build-macos.sh   -> dist/Trailhead.app and dist/trailhead-<version>-macos-arm64.dmg
# Needs uv and the Xcode command line tools (iconutil, codesign, hdiutil). The GitHub workflow runs the same script.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ "$(uname -s)" != Darwin ]]; then
    echo "build-macos.sh runs on macOS only" >&2
    exit 1
fi
version=$(uv run --no-project python -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')
arch=$(uname -m)

# The app and its locked dependencies, without the dev tools; PyInstaller only for the build.
uv sync --frozen --no-dev --python 3.13

# The icon, from the same SVGs as the other platforms' icons.
rm -rf build/macos
mkdir -p build/macos
QT_QPA_PLATFORM=offscreen uv run --frozen --no-dev python packaging/icons/render_icons.py --iconset build/macos/Trailhead.iconset
iconutil -c icns build/macos/Trailhead.iconset -o build/macos/Trailhead.icns

uv run --frozen --no-dev --with pyinstaller pyinstaller packaging/pyinstaller/trailhead.spec --noconfirm --clean

# Not notarized: an ad-hoc signature, which Apple Silicon requires to run anything at all. Gatekeeper still asks the
# user to allow it once (System Settings > Privacy & Security > Open Anyway).
codesign --force --deep --sign - dist/Trailhead.app
codesign --verify --deep --strict dist/Trailhead.app

# A disk image with the app next to an Applications link, to drag it across.
dmg="dist/trailhead-$version-macos-$arch.dmg"
stage=build/macos/dmg
rm -rf "$stage" "$dmg"
mkdir -p "$stage"
cp -R dist/Trailhead.app "$stage/"
ln -s /Applications "$stage/Applications"
hdiutil create -volname "Trailhead $version" -srcfolder "$stage" -fs HFS+ -format UDZO -ov "$dmg"

echo "Disk image: $dmg"
