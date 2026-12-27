#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="idle-shutdown-guard"
VERSION="${1:-}"

SPEC_VERSION="$(awk '/^Version:/ { print $2; exit }' "$ROOT_DIR/packaging/$NAME.spec")"
VERSION="${VERSION:-$SPEC_VERSION}"
[[ "$VERSION" == "$SPEC_VERSION" ]] || { echo "Version must match $SPEC_VERSION" >&2; exit 1; }
RPM_RELEASE="$(awk '/^Release:/ { print $2; exit }' "$ROOT_DIR/packaging/$NAME.spec" | sed 's/%.*//')"
DEB_VERSION="$VERSION-$RPM_RELEASE"

DIST_DIR="$ROOT_DIR/dist"
BUILD_DIR="$(mktemp -d /tmp/idle-shutdown-guard.XXXXXXXX)"
trap 'rm -rf -- "$BUILD_DIR"' EXIT
RPM_TOPDIR="$BUILD_DIR/rpmbuild"
DEB_ROOT="$BUILD_DIR/debroot"

mkdir -p "$DIST_DIR"
find "$DIST_DIR" -maxdepth 1 -type f -name "$NAME*.rpm" -delete
find "$DIST_DIR" -maxdepth 1 -type f -name "$NAME*.deb" -delete
find "$DIST_DIR" -maxdepth 1 -type f -name "$NAME*.tar.gz" -delete
mkdir -p "$RPM_TOPDIR"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}

SOURCE_ARCHIVE="$DIST_DIR/$NAME-$VERSION.tar.gz"
tar \
  --mode='go-w' \
  --exclude=".git" \
  --exclude="build" \
  --exclude="dist" \
  --exclude="__pycache__" \
  --exclude=".pytest_cache" \
  --exclude="*.pyc" \
  --transform "s,^,$NAME-$VERSION/," \
  -czf "$SOURCE_ARCHIVE" \
  -C "$ROOT_DIR" .
cp "$SOURCE_ARCHIVE" "$RPM_TOPDIR/SOURCES/"

if command -v rpmbuild >/dev/null 2>&1; then
  rpmbuild \
    --define "_topdir $RPM_TOPDIR" \
    --nodeps \
    -ba "$ROOT_DIR/packaging/$NAME.spec"
  find "$RPM_TOPDIR/RPMS" -type f -name "*.rpm" \
    -exec cp {} "$DIST_DIR/" \;
else
  echo "rpmbuild is not installed; skipping RPM build" >&2
fi

if command -v dpkg-deb >/dev/null 2>&1; then
  install -Dpm0755 "$ROOT_DIR/src/$NAME" "$DEB_ROOT/usr/bin/$NAME"
  install -Dpm0644 "$ROOT_DIR/config/config.ini" "$DEB_ROOT/etc/$NAME/config.ini"
  install -Dpm0644 "$ROOT_DIR/desktop/$NAME.desktop" "$DEB_ROOT/etc/xdg/autostart/$NAME.desktop"
  install -Dpm0644 "$ROOT_DIR/desktop/$NAME-settings.desktop" "$DEB_ROOT/usr/share/applications/$NAME-settings.desktop"
  install -Dpm0644 "$ROOT_DIR/systemd/$NAME.service" "$DEB_ROOT/usr/lib/systemd/user/$NAME.service"
  install -Dpm0644 "$ROOT_DIR/icons/$NAME.svg" "$DEB_ROOT/usr/share/icons/hicolor/scalable/apps/$NAME.svg"
  install -Dpm0644 "$ROOT_DIR/README.md" "$DEB_ROOT/usr/share/doc/$NAME/README.md"
  install -Dpm0644 "$ROOT_DIR/RELEASE.md" "$DEB_ROOT/usr/share/doc/$NAME/RELEASE.md"
  install -Dpm0644 "$ROOT_DIR/LICENSE" "$DEB_ROOT/usr/share/doc/$NAME/copyright"
  install -Dpm0644 "$ROOT_DIR/packaging/deb/conffiles" "$DEB_ROOT/DEBIAN/conffiles"
  sed "s/@DEB_VERSION@/$DEB_VERSION/g" "$ROOT_DIR/packaging/deb/control.in" > "$DEB_ROOT/DEBIAN/control"
  chmod -R go-w "$DEB_ROOT"
  dpkg-deb --root-owner-group --build "$DEB_ROOT" "$DIST_DIR/${NAME}_${DEB_VERSION}_all.deb"
else
  echo "dpkg-deb is not installed; skipping DEB build" >&2
fi

find "$DIST_DIR" -maxdepth 1 -type f -print | sort
