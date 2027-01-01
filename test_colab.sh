#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

SESSION="${1:-go-test}"
ARCHIVE="$(mktemp -t go-tests-XXXXXX.tar.gz)"

if command -v colab >/dev/null 2>&1; then
    COLAB="colab"
elif [[ -x "$PROJECT_DIR/.venv/bin/colab" ]]; then
    COLAB="$PROJECT_DIR/.venv/bin/colab"
else
    echo "Error: 'colab' CLI not found on PATH or in .venv/bin/colab" >&2
    exit 1
fi

cleanup() {
    rm -f "$ARCHIVE"
    "$COLAB" stop -s "$SESSION" >/dev/null 2>&1 || true
}
trap cleanup EXIT

"$COLAB" new -s "$SESSION"

tar -czf "$ARCHIVE" src test pyproject.toml
"$COLAB" upload -s "$SESSION" "$ARCHIVE" /content/go-tests.tar.gz

"$COLAB" exec -s "$SESSION" << 'EOF'
import sys
import tarfile
import pytest

with tarfile.open("/content/go-tests.tar.gz") as tf:
    tf.extractall("/content")

if "/content/src" not in sys.path:
    sys.path.insert(0, "/content/src")

sys.exit(pytest.main(["-v", "/content/test"]))
EOF
