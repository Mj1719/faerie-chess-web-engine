// Phase 1 transport: intentionally independent of the existing app.js.
export function parseEngineOutput(raw, mode = 'position') {
  if (raw.startsWith('ERROR:')) throw new Error(raw.slice(6).trim());
  const lines = raw.split(/\r?\n/);
  const fen = lines.find(l => l.startsWith('Fen:'))?.slice(4).trim();
  const checkers = (lines.find(l => l.startsWith('Checkers:'))?.slice(9).trim() || '').split(/\s+/).filter(Boolean);
  const perft = {};
  for (const line of lines) {
    const m = line.match(/^([a-h][1-8][a-h][1-8][a-z]?):\s*(\d+)\s*$/);
    if (m) perft[m[1]] = Number(m[2]);
  }
  const nodes = Number(lines.find(l => l.startsWith('Nodes searched:'))?.split(':')[1]);
  if (!fen || !Number.isFinite(nodes)) throw new Error('Incomplete engine response');
  const best = lines.find(l => l.startsWith('bestmove '))?.split(/\s+/)[1] || null;
  const infos = lines.filter(l => l.startsWith('info ') && l.includes(' score ') && l.includes(' pv '));
  const exact = infos.filter(l => !/\b(lowerbound|upperbound)\b/.test(l));
  const info = (exact.length ? exact : infos).at(-1) || '';
  const scoreMatch = info.match(/\bscore (cp|mate) (-?\d+)/);
  const score = scoreMatch ? {kind: scoreMatch[1], value: Number(scoreMatch[2]) * (fen.split(' ')[1] === 'w' ? 1 : -1)} : null;
  if (['depth','nodes','movetime'].includes(mode) && Object.keys(perft).length && (!best || !(best in perft) || !score)) throw new Error('Search did not return a valid scored legal move');
  return {fen, checkers, legal: Object.keys(perft), perft, nodes, best, score, depth: Number(info.match(/\bdepth (\d+)/)?.[1]) || null, bound: !!infos.length && !exact.length, pv: info.includes(' pv ') ? info.split(' pv ')[1].trim().split(/\s+/) : [], network: 'classical', raw};
}
export function normalizeRequest(req = {}) {
  const {ini = '', fen = '', moves = [], mode = 'position', limit = 0} = req;
  if (typeof ini !== 'string' || typeof fen !== 'string' || /[\r\n]/.test(fen) || !Array.isArray(moves) || moves.length > 1000 || moves.some(m => typeof m !== 'string' || !/^[a-h][1-8][a-h][1-8][a-z]?$/.test(m))) throw new Error('Invalid engine request');
  if (!Number.isInteger(limit) || !['position','perft','depth','nodes','movetime'].includes(mode)) throw new Error('Invalid search parameters');
  return {ini, fen, moves: moves.join(' '), mode, limit};
}
export function runEngine(engine, request) {
  const r = normalizeRequest(request);
  return parseEngineOutput(engine.run(r.ini, r.fen, r.moves, r.mode, r.limit), r.mode);
}
