#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")/.." && pwd)"
rm -rf "$D/dist/ClashNodeLock.app"
osacompile -o "$D/dist/ClashNodeLock.app" "$D/scripts/launcher.scpt" 2>&1
echo "Built: $D/dist/ClashNodeLock.app"
