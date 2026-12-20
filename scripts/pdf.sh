#!/bin/sh
set -eu
if [ "$(uname -s)" != Darwin ]; then
    echo "PDF generation requires macOS, AppKit and PDFKit. See docs/running-on-different-machines.md." >&2
    exit 1
fi
cd "$(dirname "$0")/.."
work=$(mktemp -d "${TMPDIR:-/tmp}/throughline-pdf.XXXXXX")
trap 'rm -rf "$work"' EXIT
swiftc scripts/pdf/*.swift -o "$work/render"
"$work/render" "$@"
