#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"; dev="${1:?Add meg a külön fejlesztői mappát}"
mkdir -p "$dev/projects" "$dev/cache"
stamp="$(date +%Y%m%d%H%M%S)"
app="$dev/Szimi Studio 2-$stamp.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
swiftc -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library -module-cache-path "$dev/cache" Mac/Studio2/Studio.swift Mac/Studio2/DeviceImport.swift Mac/Studio2/ReceiptReview.swift Mac/Studio2/PackageReview.swift Mac/Studio2/PriceLinkView.swift Mac/Studio2/CameraReview.swift Mac/Studio2/DeliverySimulation.swift Mac/Scenes.swift -o "$app/Contents/MacOS/Studio2"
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
echo "$app"
