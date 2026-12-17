#!/bin/bash
# Reference solution: installs the identifier at /app/identify.py.
set -euo pipefail
APP_DIR="${APP_DIR:-/app}"
cp "$(dirname "$0")/identify.py" "$APP_DIR/identify.py"
