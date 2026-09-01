#!/usr/bin/env bash
# Build a model-free AppImage. Run from a Linux x86_64 machine.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKDIR="${APPIMAGE_WORKDIR:-$PROJECT_ROOT/.build/appimage}"
OUTPUT_DIR="${APPIMAGE_OUTPUT_DIR:-$PROJECT_ROOT/dist}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
LINUXDEPLOY="${LINUXDEPLOY:-linuxdeploy}"
APPIMAGETOOL="${APPIMAGETOOL:-appimagetool}"

for tool in "$PYTHON_BIN" "$LINUXDEPLOY" "$APPIMAGETOOL"; do
    command -v "$tool" >/dev/null || {
        echo "Required build tool not found: $tool" >&2
        exit 1
    }
done

mkdir -p "$WORKDIR" "$OUTPUT_DIR"
VENV="$WORKDIR/venv"
if [[ ! -x "$VENV/bin/python" ]]; then
    "$PYTHON_BIN" -m venv "$VENV"
fi
"$VENV/bin/pip" install --upgrade pip
"$VENV/bin/pip" install "$PROJECT_ROOT[gui,appimage-build]"
command -v "$VENV/bin/pyside6-deploy" >/dev/null || {
    echo "pyside6-deploy is unavailable in the build environment" >&2
    exit 1
}

DEPLOY_DIR="$WORKDIR/deploy"
SPEC="$WORKDIR/pysidedeploy.spec"
sed \
    -e "s|^project_dir = .*|project_dir = $PROJECT_ROOT|" \
    -e "s|^exec_directory =.*|exec_directory = $DEPLOY_DIR|" \
    "$PROJECT_ROOT/packaging/pysidedeploy.spec" > "$SPEC"
"$VENV/bin/pyside6-deploy" --config-file "$SPEC" --force --keep-deployment-files

DIST_DIR="$DEPLOY_DIR/voice2text.dist"
EXECUTABLE="$DIST_DIR/appimage_entry.bin"
if [[ ! -x "$EXECUTABLE" ]]; then
    echo "Frozen executable missing: $EXECUTABLE" >&2
    exit 1
fi

APPDIR="$WORKDIR/AppDir"
mkdir -p \
    "$APPDIR/usr/bin" \
    "$APPDIR/usr/plugins" \
    "$APPDIR/usr/share/applications" \
    "$APPDIR/usr/share/icons/hicolor/scalable/apps"
cp -a "$DIST_DIR/." "$APPDIR/usr/bin/"
mv "$APPDIR/usr/bin/appimage_entry.bin" "$APPDIR/usr/bin/voice2text"
PLUGIN_DIR="$(find "$APPDIR/usr/bin" -type d -path '*/Qt/plugins' -print -quit)"
if [[ -z "$PLUGIN_DIR" || ! -f "$PLUGIN_DIR/platforms/libqxcb.so" ]]; then
    echo "The required Qt xcb platform plugin was not deployed" >&2
    exit 1
fi
cp -a "$PLUGIN_DIR/." "$APPDIR/usr/plugins/"
rm -rf "$PLUGIN_DIR"
install -m 0755 "$PROJECT_ROOT/packaging/AppRun" "$APPDIR/AppRun"
install -m 0644 "$PROJECT_ROOT/packaging/voice2text.desktop" "$APPDIR/voice2text.desktop"
install -m 0644 "$PROJECT_ROOT/packaging/voice2text.svg" "$APPDIR/voice2text.svg"
install -m 0644 "$PROJECT_ROOT/packaging/voice2text.desktop" "$APPDIR/usr/share/applications/voice2text.desktop"
install -m 0644 "$PROJECT_ROOT/packaging/voice2text.svg" "$APPDIR/usr/share/icons/hicolor/scalable/apps/voice2text.svg"

if find "$APPDIR" \( -path '*huggingface*' -o -path '*models--*' \) -print -quit | grep -q .; then
    echo "Model cache was included in the AppImage build" >&2
    exit 1
fi

"$LINUXDEPLOY" --appdir "$APPDIR" --desktop-file "$APPDIR/voice2text.desktop" --icon-file "$APPDIR/voice2text.svg"
ARCH=x86_64 "$APPIMAGETOOL" "$APPDIR" "$OUTPUT_DIR/Voice2Text-x86_64.AppImage"
ARTIFACT="$OUTPUT_DIR/Voice2Text-x86_64.AppImage"
MAX_BYTES=$((700 * 1024 * 1024))
if [[ ! -x "$ARTIFACT" || $(stat -c%s "$ARTIFACT") -ge $MAX_BYTES ]]; then
    echo "AppImage was not created or exceeds the 700 MB size limit" >&2
    exit 1
fi
echo "Created $ARTIFACT"
