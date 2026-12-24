#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"; dev="${1:?Add meg a külön fejlesztői mappát}"
# Project/cache and the executable bundle may live on different volumes.
# File Provider can attach disallowed FinderInfo after signing, so release
# candidate builds should use a verified local non-synced bundle root.
bundle_root="${2:-$dev}"
mkdir -p "$dev/projects" "$dev/cache" "$bundle_root"
stamp="$(date +%Y%m%d%H%M%S)"
app="$bundle_root/Szimi Studio 2-$stamp.app"
[[ ! -e "$app" ]] || { echo "A build célja már létezik: $app" >&2; exit 1; }
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
swiftc -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library -module-cache-path "$dev/cache" Mac/Studio2/WindowSession.swift Mac/Studio2/Studio.swift Mac/Studio2/DeviceImport.swift Mac/Studio2/ReceiptReview.swift Mac/Studio2/PackageReview.swift Mac/Studio2/PriceLinkView.swift Mac/Studio2/CameraReview.swift Mac/Studio2/ProjectFiles.swift Mac/Studio2/PublishMetadata.swift Mac/Studio2/MetadataStore.swift Mac/Studio2/EditMetadata.swift Mac/Studio2/MetadataEditor.swift Mac/Studio2/PublishPreview.swift Mac/Studio2/ChannelDelivery.swift Mac/Studio2/DeliverySimulation.swift Mac/Scenes.swift -o "$app/Contents/MacOS/Studio2"
bash Mac/build-icon.sh "$app"
cat > "$app/Contents/Info.plist" <<'PL'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>Studio2</string><key>CFBundleIdentifier</key><string>hu.beautybyszimi.desktop.development</string>
<key>CFBundleName</key><string>Szimi Studio 2</string><key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleIconFile</key><string>SzimiStudio.icns</string><key>CFBundleVersion</key><string>2</string>
</dict></plist>
PL
.hang/bin/python - "$app" "$root" "$dev" <<'PY'
import plistlib,sys
from pathlib import Path
app,root,dev=map(Path,sys.argv[1:])
with (app/'Contents/Resources/StudioConfig.plist').open('wb') as f: plistlib.dump({'root':str(root),'projects':str((dev/'projects').resolve())},f)
PY
/usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier hu.beautybyszimi.desktop.development.b$stamp" "$app/Contents/Info.plist"
# Finder/File Provider can restore FinderInfo during bundle creation. Retry only the
# freshly created development bundle, never an existing production application.
for attempt in 1 2 3; do
  xattr -cr "$app"
  if codesign --force --sign - "$app" && codesign --verify --deep --strict "$app"; then break; fi
  if [[ "$attempt" == 3 ]]; then echo "A fejlesztői csomag aláírása nem sikerült." >&2; exit 1; fi
  sleep 1
done
if [[ "$bundle_root" != "$dev" ]]; then
  # Persist a signed archive in the project workspace instead of a potentially
  # File-Provider-mutated executable bundle. Never overwrite another candidate.
  archive="$dev/Szimi Studio 2-$stamp.zip"
  [[ ! -e "$archive" ]] || { echo "Az archívum már létezik." >&2; exit 1; }
  /usr/bin/ditto -c -k --keepParent --norsrc "$app" "$archive"
  restore="$(mktemp -d "${TMPDIR:-/tmp}/studio-bundle-restore-XXXXXX")"
  /usr/bin/ditto -x -k "$archive" "$restore"
  codesign --verify --deep --strict "$restore/$(basename "$app")"
  echo "Ellenőrzött archívum: $archive"
fi
echo "$app"
