#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d "${TMPDIR:-/tmp}/throughline-pdf.XXXXXX")
trap 'rm -rf "$work"' EXIT
swiftc scripts/pdf/*.swift -o "$work/render"
"$work/render" "$@"
