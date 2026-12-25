#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python -m PyInstaller --noconfirm packaging/kernsight.spec
dist/KernSight/kernsight --version
tar czf dist/KernSight-Linux-x86_64.tar.gz -C dist KernSight
stage=$(mktemp -d)
mkdir -p "$stage"/{opt,usr/bin,usr/share/applications,usr/share/icons/hicolor/scalable/apps}
cp -a dist/KernSight "$stage/opt/"
for binary in kernsight KernSightDesktop; do
 ln -s "/opt/KernSight/$binary" "$stage/usr/bin/$binary"
done
cp packaging/linux/kernsight.desktop "$stage/usr/share/applications/"
cp kernsight/resources/logo/k.svg "$stage/usr/share/icons/hicolor/scalable/apps/kernsight.svg"
for type in deb rpm; do
 fpm -s dir -t "$type" -n kernsight -v 1.0.0 -a x86_64 -C "$stage" -p "dist/kernsight-1.0.0.$type" opt usr
done
cp packaging/linux/kernsight.desktop "$stage/"
cp kernsight/resources/logo/k.svg "$stage/kernsight.svg"
printf '%s\n' '#!/bin/sh' 'exec "$APPDIR/opt/KernSight/KernSightDesktop" "$@"' > "$stage/AppRun"
chmod +x "$stage/AppRun"
ARCH=x86_64 appimagetool "$stage" dist/KernSight-x86_64.AppImage
cd dist
sha256sum *.tar.gz *.deb *.rpm *.AppImage > SHA256SUMS
