// Execute the app's acceptance code and post-draw observer without Android.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert').strict;
const app = fs.readFileSync(process.argv[2], 'utf8');
function between(a, b) {
  const start = app.indexOf(a);
  const end = app.indexOf(b, start);
  assert(start >= 0 && end > start);
  return app.slice(start, end);
}
const source = between('  let pendingTrace', '  function pollNativeBridgeFrame') +
  'function renderEnd(){' + between('    if (pendingTrace)', '    requestAnimationFrame(renderFrame)') + '}';
function simulate(tracing) {
  let now = 800;
  const events = [];
  const state = {targetFreq: 0, autoString: true, nativePendingHits: 0, nativeLastTrackTs: 0,
    nativeHarmonics: [], nativeDisplayHarmCents: [], appMode: 'basic'};
  const context = {window: {Model110Trace: {observe: (...args) => events.push(args)}},
    state, getEffectiveA4: () => 440, getActivePresetInfo: () => ({strings: []}),
    getActiveTranspositionSemi: () => 0, getWrittenOctave: () => 4,
    performance: {now: () => now}};
  vm.runInNewContext(source, context);
  const states = [];
  for (let i = 0; i < 6; ++i) {
    const hz = i === 0 ? 260.24 : 4200;
    const frame = {sequence: i + 1, mono: {status: 'tracked', hz, targetHz: hz, cents: 0},
      activeMode: 'MONO', clarity: 0.6, muted: i === 5};
    if (tracing) frame.traceSession = 7;
    if (i === 4) {
      frame.mono = {status: 'missing'};
      now += 1200;
    }
    context.window.__tuner110ApplyNativeFrame(frame);
    now++;
    context.renderEnd();
    context.renderEnd();
    now += 24;
    states.push(JSON.stringify(state));
  }
  return {events, states};
}
const off = simulate(false);
const on = simulate(true);
assert.deepEqual(on.states, off.states);
assert.deepEqual(off.events, []);
assert.deepEqual(on.events.map(e => e[2]), [0,4, 2,4, 2,4, 0,4, 1,4, 3,4]);
assert.deepEqual(on.events.filter(e => e[2] === 4).map(e => e[5]), [260.24,260.24,260.24,4200,0,0]);
assert(on.events.every((e,i) => e[0] === 7 && e[1] === 1 + Math.floor(i / 2)));
console.log('6 input frames, identical WebView state with trace on/off, 6 decisions and 6 draw observations');
