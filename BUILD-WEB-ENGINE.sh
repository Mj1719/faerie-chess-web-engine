#!/usr/bin/env bash
# Run from a shell with the Emscripten SDK activated and GNU make available.
set -euo pipefail
cd "$(dirname "$0")"
command -v em++ >/dev/null || { echo 'Emscripten (em++) is missing. Activate emsdk or use the GitHub Actions build kit.' >&2; exit 1; }
command -v node >/dev/null || { echo 'Node.js is required for regression tests.' >&2; exit 1; }
make -C engine-source/src -f Makefile_web wasm -j "${JOBS:-2}"
node web-phase1/tests/test-wasm.mjs
