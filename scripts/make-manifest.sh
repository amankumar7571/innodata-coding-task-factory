#!/bin/bash
# Regenerate SHA256SUMS — the hash manifest for the shipped dataset.
# Covers every file under tasks/ (the 12 Harbor task packages).
# A fresh pipeline render is byte-identical, so the manifest is stable
# across re-renders; regenerate after any spec change + rebuild.
# Verify with: sha256sum -c SHA256SUMS
set -eu
cd "$(dirname "$0")/.."

find tasks -type f | sort | xargs sha256sum > SHA256SUMS
echo "wrote SHA256SUMS ($(wc -l < SHA256SUMS) files)"
sha256sum -c SHA256SUMS --quiet && echo "manifest verifies OK"
