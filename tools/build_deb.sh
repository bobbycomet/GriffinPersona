#!/bin/sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
PACKAGE_ROOT="$ROOT_DIR/pkgroot"
OUTPUT_DIR=${1:-"$ROOT_DIR/dist"}
LIB_DIR="$PACKAGE_ROOT/usr/lib/griffin-persona"

mkdir -p "$LIB_DIR/helper" "$OUTPUT_DIR"
rm -rf "$LIB_DIR/griffin_persona"
cp -a "$ROOT_DIR/griffin_persona" "$LIB_DIR/griffin_persona"
cp "$ROOT_DIR/catalog.json" "$LIB_DIR/catalog.json"
cp "$ROOT_DIR/helper/griffin-persona-helper" "$LIB_DIR/helper/griffin-persona-helper"
chmod 0755 "$LIB_DIR/helper/griffin-persona-helper"
chmod 0644 "$LIB_DIR/catalog.json"
find "$LIB_DIR" -type d -name __pycache__ -prune -exec rm -rf {} +
find "$LIB_DIR" -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete

VERSION=$(awk '$1 == "Version:" { print $2; exit }' "$PACKAGE_ROOT/DEBIAN/control")
if [ -z "$VERSION" ]; then
    echo "Missing Version field in Debian control file." >&2
    exit 1
fi

chmod 0755 "$PACKAGE_ROOT/DEBIAN/postinst" "$PACKAGE_ROOT/DEBIAN/postrm"
dpkg-deb --build --root-owner-group \
    "$PACKAGE_ROOT" "$OUTPUT_DIR/griffin-persona_${VERSION}_amd64.deb"
