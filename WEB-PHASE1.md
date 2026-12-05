# Faerie Chess — Web engine preparation (Phase 1)

## Status

The browser transport and conditional single-thread engine build have been implemented against the exact uploaded `training project(1).zip` fork. The actual WASM binary has **not** been generated: the development environment has no Emscripten compiler (`em++: not found`) and could not resolve github.com to install one. The build workflow is supplied but has not been executed on GitHub. The existing Laboratory remains the master project. No changes to `app.js`, `index.html` at the project root, Python backend, training data, models, native binaries, or recruitment rules are needed for this phase.

## What is implemented

- A conditional `FAERIE_WEB_SINGLE_THREAD` build uses synchronous engine search within a dedicated browser Web Worker. Existing native builds do not enable the macro. No shared-memory headers or pthread pool are intended for the web build.
- The C++ bridge exposes bounded position, perft, depth, node and time requests. It loads one `faerie-lab:chess` variant at a time, rejects illegal move history and clears search state between requests. It always disables NNUE; no networks are bundled. Existing NNUE inference source remains in the engine fork for compatibility, but is not exposed by the bridge. The training code is not shipped.
- Existing move generation, custom Fox/Gryphon paths, king safety and evaluation algorithms are reused. The worker reports legal moves, FEN, checkers, best move, score (White perspective) and PV. Phase 2 will translate server.config and wire this to the current frontend; only a diagnostic page is provided now.
- The bridge takes trusted variant configurations/FENs from the future roster adapter. This diagnostic interface is not a general untrusted FEN/INI validation service.

## Recommended build: GitHub Actions (no compiler on your laptop)

Use the separate **Web Engine Build Kit** ZIP in a new empty GitHub repository (private is fine). It contains the corresponding engine source, license and test fixtures, not your complete project. Include hidden folder `.github` when committing. Do not upload your full training folder. The kit is a generated build snapshot, not a second master frontend.

1. Unzip the kit into a new folder and commit all files to your new GitHub repository (GitHub Desktop or Git CLI).
2. On GitHub open Actions → Build Faerie Chess Web Engine → Run workflow. The workflow uses the official Emscripten 3.1.74 Docker image, compiles and runs all 236 regression fixtures in Node. If compilation or tests fail, inspect the job log; there is deliberately no fake fallback or artifact on failure.
3. After a successful run, download the `faerie-web-engine-test` artifact. Extract it into a separate directory and serve that directory over HTTP (for example `py -3 -m http.server 8765` from that directory). Open `http://localhost:8765/` and run both buttons. Standard perft depth 3 must report 8902. The Faerie test must return a legal best move and a classical score.
4. Copy only the generated `engine/faerie-engine.mjs` and `engine/faerie-engine.wasm` into your master project's `web-phase1/engine/` folder, then use `START-WEB-ENGINE-TEST.bat`. Keep the two engine files together.

This workflow compiles and tests only; it does not publish a website. GitHub usage limits depend on your account. If you redistribute the engine binary publicly, provide its corresponding source and GPL notices, e.g. link the exact source repository/revision and preserve COPYING.

## Alternative: local build

Install and activate Emscripten SDK 3.1.74 using the official instructions: https://emscripten.org/docs/getting_started/downloads.html . In a shell with GNU make, Node.js and `em++` available (WSL Linux is one option), run `bash BUILD-WEB-ENGINE.sh` from the master project or clean build kit. The script compiles the engine and runs Node parity tests. The output is `web-phase1/engine/`. Use an HTTP server, not file://, for the diagnostic page.

## Verification actually completed

- Built an unmodified Linux native reference from the uploaded engine sources, with classical evaluation, no NNUE embedding.
- Built the proposed web single-thread C++ bridge as a separate Linux native executable, with the same single-thread macro and 32-bit magic-index path selected for the browser target (native pointer width remains 64-bit).
- 236 regression fixtures passed: 222 independent Fox/Gryphon oracle positions (34 depth-2 perft comparisons), plus 14 native reference cases including standard perft(3)=8902, configurations covering all 26 supported non-royal recruits, and 10 fixed-depth searches. All checkers, legal moves, perft counts and reference FENs matched; all 10 best moves and scores matched the unmodified native reference. Invalid-move recovery, variant reloads, node/time searches and JavaScript response parsing also passed in the native harness.
- Actual WASM compilation, WASM regression suite, browser Worker and Windows Laboratory regression have not been run. The build recipe is provisional until the compiler and browser checks pass. No existing desktop executable has been replaced.

Native testing (Linux): `make -C engine-source/src -f Makefile_web native -j2`, then `python3 web-phase1/tests/test_native.py`, then `node web-phase1/tests/test-native-transport.mjs "$(pwd)/web-phase1/native-test/faerie-web-native"`. The saved fixtures are generated from the existing independent oracle and original native engine; `generate_fixtures.py` requires the full master project and native reference executable, so it is not required in the standalone kit.

## Next milestone

Only after the WASM regression suite and browser smoke test pass, adapt the current shared frontend to use the worker and port its current variant configuration and counter-picking backend. The Laboratory retains its existing server and research functionality.
