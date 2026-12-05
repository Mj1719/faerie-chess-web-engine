import {runEngine} from './engine-client.mjs';
let enginePromise;
function load() {
  if (!enginePromise) enginePromise = import('./engine/faerie-engine.mjs').then(({default: createEngine}) => createEngine());
  return enginePromise;
}
// The worker owns the single-threaded engine. Requests are serialized.
let queue = Promise.resolve();
self.onmessage = ({data}) => {
  queue = queue.then(async () => {
    const {id, action, request} = data || {};
    try {
      const engine = await load();
      const result = action === 'identify' ? {name: engine.identify(), network:'classical'} : action === 'run' ? runEngine(engine, request) : (() => {throw new Error('Unknown action');})();
      self.postMessage({id, ok:true, result});
    } catch (error) { self.postMessage({id, ok:false, error: String(error?.message || error)}); }
  });
};
