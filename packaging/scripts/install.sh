#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SOURCE_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}
BIN_HOME=${HOME}/.local/bin
APP_ROOT="$DATA_HOME/codevision"
DESKTOP_HOME=${XDG_DATA_HOME:-$HOME/.local/share}/applications
ICON_HOME=${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps

mkdir -p "$APP_ROOT" "$BIN_HOME" "$DESKTOP_HOME" "$ICON_HOME"
rm -rf "$APP_ROOT/src" "$APP_ROOT/resources"
cp -R "$SOURCE_ROOT/src" "$APP_ROOT/src"
cp -R "$SOURCE_ROOT/resources" "$APP_ROOT/resources"
cp "$SOURCE_ROOT/pyproject.toml" "$APP_ROOT/pyproject.toml"
cp "$SOURCE_ROOT/requirements.txt" "$APP_ROOT/requirements.txt"
cp "$SOURCE_ROOT/setup.cfg" "$APP_ROOT/setup.cfg"
if [ -f "$SOURCE_ROOT/LICENSE" ]; then
    cp "$SOURCE_ROOT/LICENSE" "$APP_ROOT/LICENSE"
fi

if [ ! -x "$APP_ROOT/venv/bin/python" ]; then
    python3 -m venv --system-site-packages "$APP_ROOT/venv"
fi
"$APP_ROOT/venv/bin/pip" install --upgrade pip
"$APP_ROOT/venv/bin/pip" install -r "$APP_ROOT/requirements.txt"
mkdir -p "$APP_ROOT/build"
cd "$APP_ROOT"
"$APP_ROOT/venv/bin/pip" install --no-deps --editable .

cp "$SOURCE_ROOT/packaging/cli/cv" "$BIN_HOME/cv"
chmod 755 "$BIN_HOME/cv"
cp "$SOURCE_ROOT/packaging/desktop/org.codevision.CodeVision.desktop" "$DESKTOP_HOME/org.codevision.CodeVision.desktop"
cp "$SOURCE_ROOT/resources/icons/cv.png" "$ICON_HOME/org.codevision.CodeVision.png"
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f "${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor" >/dev/null 2>&1 || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$DESKTOP_HOME" >/dev/null 2>&1 || true
fi

printf 'CodeVision installed. Ensure %s is on PATH, then run: cv\n' "$BIN_HOME"
