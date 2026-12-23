#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
app="$(mktemp -d)/Szimi Studio.app"
mkdir -p "$app/Contents/MacOS"
swiftc -target arm64-apple-macos14.0 -parse-as-library -swift-version 5 -module-cache-path "$PWD/.local/modules-menu" Mac/Desktop.swift Mac/Scenes.swift -o "$app/Contents/MacOS/SzimiStudio"
cat > "$app/Contents/Info.plist" <<'PL'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>SzimiStudio</string>
<key>CFBundleIdentifier</key><string>hu.beautybyszimi.desktop</string>
<key>CFBundleName</key><string>Szimi Studio</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1</string>
<key>NSDocumentsFolderUsageDescription</key><string>A helyi videók és az időzített megjegyzések eléréséhez.</string>
</dict></plist>
PL
xattr -d com.apple.FinderInfo "$app" 2>/dev/null || true
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
ditto "$app" "Szimi Studio.app"
codesign --verify --deep "Szimi Studio.app"
