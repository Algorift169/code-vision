#!/bin/sh
set -eu

DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}
BIN_HOME=${HOME}/.local/bin
rm -rf "$DATA_HOME/codevision"
rm -f "$BIN_HOME/cv"
rm -f "$DATA_HOME/applications/org.codevision.CodeVision.desktop"
rm -f "$DATA_HOME/icons/hicolor/256x256/apps/org.codevision.CodeVision.png"

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f "$DATA_HOME/icons/hicolor" >/dev/null 2>&1 || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$DATA_HOME/applications" >/dev/null 2>&1 || true
fi

printf 'CodeVision native files removed. User projects and settings were preserved.\n'
