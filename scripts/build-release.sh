#!/usr/bin/env bash
# Build the Linux part of a release on this computer, without GitHub, and start it once on demo data:
#   scripts/build-release.sh                -> dist/release-<version>/, from the current commit
#   scripts/build-release.sh v0.1.6         -> from a tag or any other commit
#   scripts/build-release.sh --out DIR ...  -> somewhere else
# The folder gets the Flatpak, RELEASE-NOTES.md and SHA256SUMS, and appears only when the build and the check pass.
# Needs flatpak. It works on a fresh clone, so uncommitted changes are never included.
# The Windows installer is built on Windows (scripts/build-windows.ps1), the disk image on a Mac (scripts/build-macos.sh).
set -euo pipefail
cd "$(dirname "$0")/.."

app=com.ericstager.Trailhead
ref=HEAD
out=
while [[ $# -gt 0 ]]; do
    case $1 in
        --out) out=$(realpath -m "${2:?--out needs a folder}"); shift 2 ;;
        -*) sed -n '2,/^set /{/^#/s/^# \?//p}' "$0"; exit 2 ;;
        *) ref=$1; shift ;;
    esac
done
for tool in git flatpak python3; do
    command -v "$tool" >/dev/null || { echo "error: $tool is not installed" >&2; exit 1; }
done

commit=$(git rev-parse --verify "$ref^{commit}")
mkdir -p dist
work=$(mktemp -d "$PWD/dist/release-build.XXXXXX")
trap 'trap - INT TERM; echo "stopped; unfinished files are in $work" >&2; kill 0' INT TERM
refuse() { echo "error: $1" >&2; rm -rf "$work"; exit 1; }

src=$work/src
git clone --quiet --no-hardlinks --no-checkout . "$src"
git -C "$src" checkout --quiet --detach "$commit"

version=$(python3 -c 'import sys, tomllib; print(tomllib.load(open(sys.argv[1], "rb"))["project"]["version"])' \
    "$src/pyproject.toml")
in_app=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$src/src/trailhead/__init__.py")
[[ $in_app == "$version" ]] || refuse "pyproject.toml says $version but trailhead.__version__ is $in_app"
out=${out:-$PWD/dist/release-$version}
[[ ! -e $out ]] || refuse "$out already exists. Move it away first, or choose another folder with --out."
mkdir "$work/release"
python3 "$src/packaging/release_notes.py" "$version" > "$work/release/RELEASE-NOTES.md" ||
    refuse "no release notes for $version"

echo "Trailhead $version, commit ${commit:0:7}"
if [[ $(git rev-parse --quiet --verify "refs/tags/v$version^{commit}") != "$commit" ]]; then
    echo "warning: this commit is not tagged v$version, so this is a test build" >&2
fi
if [[ $ref == HEAD ]] && ! git diff --quiet HEAD; then
    echo "warning: uncommitted changes are NOT included" >&2
fi

# Install the bundle in a throwaway Flatpak folder and start it with a throwaway home, offline. It can't see or
# replace an installed Trailhead or its portfolios.
check_flatpak() {
    local home=$work/home
    mkdir -p "$home"
    export FLATPAK_USER_DIR=$work/flatpak
    flatpak install --user --noninteractive --no-deps --no-related "$1"
    local run=(env HOME="$home" XDG_DATA_HOME="$home/.local/share" XDG_CONFIG_HOME="$home/.config"
        XDG_CACHE_HOME="$home/.cache" flatpak run --user --unshare=network
        --no-talk-name=org.freedesktop.Notifications --env=QT_QPA_PLATFORM=offscreen --filesystem="$work")
    "${run[@]}" --command=python3 "$app" "$src/tools/sample_data.py" "$work/demo.db"
    timeout 120 "${run[@]}" "$app" --db "$work/demo.db" --quit-after 15
}

step() {
    local name=$1; shift
    echo "$name... (log: $work/$name.log)"
    "$@" > "$work/$name.log" 2>&1 < /dev/null &
    if wait "$!"; then
        echo "ok      $name"
    else
        echo "FAILED  $name; the end of its log:"
        tail -n 20 "$work/$name.log" | sed 's/^/    /'
        echo "error: no release folder written. The full logs are in $work" >&2
        exit 1
    fi
}
step build "$src/scripts/build-flatpak.sh"
bundle=$src/dist/flatpak/trailhead-$version.flatpak
if flatpak info --system org.kde.Platform//6.11 >/dev/null 2>&1; then
    # A function in an "if" or "||" ignores set -e, so the check runs in a shell of its own.
    export -f check_flatpak
    export work src app
    step check bash -euo pipefail -c 'check_flatpak "$1"' check "$bundle"
else
    echo "warning: not started as a check: that needs the KDE 6.11 runtime installed for the whole system" >&2
fi

cp "$bundle" "$work/release/"
(cd "$work/release" && sha256sum -- *.flatpak > SHA256SUMS)
mkdir -p "$(dirname "$out")"
mv "$work/release" "$out"
rm -rf "$work"
echo
echo "Release files in $out:"
cat "$out/SHA256SUMS"
