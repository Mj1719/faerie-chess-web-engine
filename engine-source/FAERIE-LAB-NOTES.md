# Faerie Chess Laboratory bent-movement fork, v0.3

Based on the user-provided `Fairy-Stockfish-master.zip`. The upstream notices,
authors and GPL license are retained. This modification is distributed under the
same license as the engine, GNU GPL v3 or later.

Private Betza extensions: `W-F` (Fox) and `F-R` (Gryphon). Both permit stopping
after the first step. Captures terminate movement. This extension is intended
for ordinary 8x8 chess-style variants, not arbitrary board sizes or variant
rule combinations. The source changes are marked in piece parsing, bitboards,
position/check handling, move generation, evaluation and engine identification.

Exact bent movement and obstruction paths are used for move generation,
attackers-to queries, pins, check evasions, checking moves, castling safety and
static exchange attack refreshes. Generic engine evaluation remains approximate;
Fox uses an 85% raw Knight/Wazir value surrogate, Gryphon uses Rook/Ferz as its
initial material-value surrogate. Neither is coupled to recruitment salaries.

Build: `make -j4 build ARCH=x86-64 largeboards=no nnue=no debug=yes optimize=yes`
from `src` (add `COMP=mingw` in Windows MSYS2 UCRT64). Tests:
`python tests/test_faerie_bent.py src/stockfish` (or `.exe`) from this directory.

Linux test result: 222 positions matched the independent legal-move/check oracle,
34 depth-2 perft comparisons, 6 depth-5 searches, standard chess perft(3)=8902.
Windows compilation is not yet verified. Tests run before the Laboratory build
script installs the Windows binary.
