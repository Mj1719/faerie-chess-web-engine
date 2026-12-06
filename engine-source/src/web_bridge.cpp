// Faerie Chess web transport, GPL-3.0-or-later, same license as Fairy-Stockfish.
#include <iostream>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include "bitboard.h"
#include "endgame.h"
#include "evaluate.h"
#include "piece.h"
#include "position.h"
#include "search.h"
#include "thread.h"
#include "tt.h"
#include "uci.h"
#include "variant.h"
#ifdef __EMSCRIPTEN__
#include <emscripten/bind.h>
#endif
using namespace Stockfish;
namespace {
std::string previousIni;
bool initialized = false;
void initialize() {
    if (initialized) return;
    char name[] = "faerie-web"; char* argv[] = {name, nullptr};
    pieceMap.init(); variants.init(); CommandLine::init(1, argv);
    UCI::init(Options); Tune::init();
    Options["Use NNUE"] = std::string("false");
    PSQT::init(variants.find("chess")->second);
    Bitboards::init(); Position::init(); Bitbases::init(); Endgames::init();
    Threads.set(1); Options["Hash"] = std::string("32"); Search::clear();
    initialized = true;
}
// Only the trusted roster/config adapter supplies INI and FEN (phase 2).
void selectVariant(const std::string& ini) {
    if (ini == previousIni && Options["UCI_Variant"] == (ini.empty() ? "chess" : "faerie-lab")) return;
    Threads.setupStates.reset();
    Options["UCI_Variant"].set_default("chess");
    auto old = variants.find("faerie-lab");
    if (old != variants.end()) { delete old->second; variants.erase(old); }
    UCI::reset_variant_cache();
    previousIni.clear();
    if (!ini.empty()) {
        if (ini.rfind("[faerie-lab:chess]", 0) != 0 || ini.find('[', 1) != std::string::npos || ini.size() > 16384)
            throw std::runtime_error("Expected one faerie-lab:chess INI section");
        std::istringstream stream(ini);
        variants.parse_istream<false>(stream);
        if (!variants.count("faerie-lab")) throw std::runtime_error("Variant rejected by engine");
        Options["UCI_Variant"].set_combo(variants.get_keys());
        Options["UCI_Variant"].set_default("faerie-lab");
    }
    previousIni = ini;
}
// Reset on entry and scope exit: the same worker also runs unrestricted analysis.
void resetStrength() {
    Options["UCI_LimitStrength"] = std::string("false");
    Options["Skill Level"] = std::string("20");
    Options["UCI_Elo"] = std::string("1350");
}
struct StrengthScope {
    ~StrengthScope() { resetStrength(); }
};
std::string runWithStrength(const std::string& ini, const std::string& fen, const std::string& moves,
                            const std::string& mode, int limit, int elo) {
    if (!(mode == "position" || (mode == "perft" && limit >= 1 && limit <= 3)
       || (mode == "depth" && limit >= 1 && limit <= 20)
       || (mode == "nodes" && limit >= 1 && limit <= 2000000)
       || (mode == "movetime" && limit >= 100 && limit <= 10000)))
        return "ERROR: invalid bounded search mode/limit";
    if (elo != 0 && (elo < 500 || elo > 2850 || elo % 50 != 0 ||
        !(mode == "depth" || mode == "nodes" || mode == "movetime")))
        return "ERROR: invalid computer strength";
    try {
        initialize(); resetStrength(); StrengthScope strengthScope;
        if (elo != 0) {
            Options["UCI_Elo"] = std::to_string(elo);
            Options["UCI_LimitStrength"] = std::string("true");
        }
        selectVariant(ini); Search::clear();
        const auto* v = variants.find(Options["UCI_Variant"])->second;
        return UCI::web_position(fen.empty() ? v->startFen : fen, moves, mode, limit);
    } catch (const std::exception& e) { return std::string("ERROR: ") + e.what(); }
}
std::string run(const std::string& ini, const std::string& fen, const std::string& moves,
                const std::string& mode, int limit) {
    return runWithStrength(ini, fen, moves, mode, limit, 0);
}
std::string identify() { initialize(); return engine_info(true); }
}
#ifdef __EMSCRIPTEN__
EMSCRIPTEN_BINDINGS(faerie_web) {
    emscripten::function("identify", &identify);
    emscripten::function("run", &run);
    emscripten::function("runWithStrength", &runWithStrength);
}
#else
int main() {
    std::string file, fen, moves, mode, limit;
    while (std::getline(std::cin, file) && std::getline(std::cin, fen)
        && std::getline(std::cin, moves) && std::getline(std::cin, mode) && std::getline(std::cin, limit)) {
        std::ostringstream ini;
        if (!file.empty()) { std::ifstream f(file); if (!f) { std::cout << "@@BEGIN@@\nERROR: missing INI\n@@END@@\n"; continue; } ini << f.rdbuf(); }
        // Optional @Elo suffix is only for the native regression transport.
        const auto sep = mode.find('@');
        const int elo = sep == std::string::npos ? 0 : std::stoi(mode.substr(sep + 1));
        std::cout << "@@BEGIN@@\n" << runWithStrength(ini.str(), fen, moves, mode.substr(0, sep), std::stoi(limit), elo) << "\n@@END@@" << std::endl;
    }
    if (initialized) Threads.set(0);
}
#endif
