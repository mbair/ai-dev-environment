#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
swiftc -swift-version 5 -module-cache-path "$PWD/.local/modules-menu" Mac/Menu.swift -o 'Szimi M4.app/Contents/MacOS/SzimiM4'
xattr -d com.apple.FinderInfo "Szimi M4.app" 2>/dev/null || true
codesign --force --sign - 'Szimi M4.app'
codesign --verify --deep --strict 'Szimi M4.app'
