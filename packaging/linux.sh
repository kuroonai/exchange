#!/usr/bin/env bash
# Package the Nuitka build (build/nuitka/app) for Linux:
#   dist/ExtensionChanger-<version>-linux-x86_64.tar.gz
#   dist/extension-changer_<version>_amd64.deb
#   dist/ExtensionChanger-<version>-linux-x86_64.AppImage
# Usage: packaging/linux.sh <version>
set -euo pipefail

VERSION="${1:?usage: packaging/linux.sh <version>}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/build/nuitka/app"
ICON="$ROOT/src/extension_changer/resources/icon.png"
WORK="$ROOT/build/linux"
DIST="$ROOT/dist"

[ -x "$APP/extension-changer" ] || { echo "Run packaging/build.py first" >&2; exit 1; }
rm -rf "$WORK"
mkdir -p "$WORK" "$DIST"

desktop_file() {  # $1 = Exec value
    cat <<DESKTOP
[Desktop Entry]
Type=Application
Name=Extension Changer
Comment=Batch change file extensions
Exec=$1
Icon=extension-changer
Categories=Utility;FileTools;
Terminal=false
DESKTOP
}

# --- tar.gz -----------------------------------------------------------------
mkdir -p "$WORK/tar"
cp -a "$APP" "$WORK/tar/extension-changer"
tar -C "$WORK/tar" -czf "$DIST/ExtensionChanger-$VERSION-linux-x86_64.tar.gz" extension-changer

# --- .deb -------------------------------------------------------------------
DEB="$WORK/deb"
mkdir -p "$DEB/DEBIAN" "$DEB/opt" "$DEB/usr/bin" "$DEB/usr/share/applications" \
         "$DEB/usr/share/icons/hicolor/256x256/apps"
cp -a "$APP" "$DEB/opt/extension-changer"
ln -s /opt/extension-changer/extension-changer "$DEB/usr/bin/extension-changer"
cp "$ICON" "$DEB/usr/share/icons/hicolor/256x256/apps/extension-changer.png"
desktop_file extension-changer > "$DEB/usr/share/applications/extension-changer.desktop"
cat > "$DEB/DEBIAN/control" <<CONTROL
Package: extension-changer
Version: $VERSION
Section: utils
Priority: optional
Architecture: amd64
Maintainer: Naveen Vasudevan <naveenovan@gmail.com>
Installed-Size: $(du -sk "$DEB/opt" | cut -f1)
Depends: libc6, libegl1, libgl1, libfontconfig1, libxkbcommon0, libdbus-1-3
Homepage: https://github.com/kuroonai/exchange
Description: Batch change file extensions
 A small desktop utility that renames (or copies) every file with one
 extension in a folder to another extension.
CONTROL
dpkg-deb --build --root-owner-group "$DEB" "$DIST/extension-changer_${VERSION}_amd64.deb"

# --- AppImage ---------------------------------------------------------------
APPDIR="$WORK/AppDir"
mkdir -p "$APPDIR/usr/lib"
cp -a "$APP" "$APPDIR/usr/lib/extension-changer"
cp "$ICON" "$APPDIR/extension-changer.png"
desktop_file extension-changer > "$APPDIR/extension-changer.desktop"
cat > "$APPDIR/AppRun" <<'APPRUN'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/lib/extension-changer/extension-changer" "$@"
APPRUN
chmod +x "$APPDIR/AppRun"

# Pinned releases, verified against checksums before anything is executed.
APPIMAGETOOL_VERSION=1.9.1
APPIMAGETOOL_SHA256=ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0
RUNTIME_VERSION=20251108
RUNTIME_SHA256=2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d

TOOL="$WORK/appimagetool"
RUNTIME="$WORK/runtime-x86_64"
curl -fsSL -o "$TOOL" \
    "https://github.com/AppImage/appimagetool/releases/download/$APPIMAGETOOL_VERSION/appimagetool-x86_64.AppImage"
curl -fsSL -o "$RUNTIME" \
    "https://github.com/AppImage/type2-runtime/releases/download/$RUNTIME_VERSION/runtime-x86_64"
echo "$APPIMAGETOOL_SHA256  $TOOL" | sha256sum -c -
echo "$RUNTIME_SHA256  $RUNTIME" | sha256sum -c -
chmod +x "$TOOL"
# --appimage-extract-and-run: build machines often have no FUSE
ARCH=x86_64 "$TOOL" --appimage-extract-and-run --runtime-file "$RUNTIME" "$APPDIR" \
    "$DIST/ExtensionChanger-$VERSION-linux-x86_64.AppImage"

ls -lh "$DIST"
