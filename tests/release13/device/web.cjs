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

// Execute the actual first-band branch and its motion integrator.
const bands = between('    const taperStrobeCents', '    if (!isProPaused) {') +
  between('      const dead = taperStrobeCents(state.displayCent);','    const { W, H } = syncCanvasSize();').trimEnd().replace(/\}$/, '');
function bandSample(harmonic, active, withTrace) {
  const state = {displayCent: 7, nativeHarmonics: [harmonic], nativeDisplayHarmCents: [-10,0,0,0],
    appMode: 'pro', nativeEngineRunning: true, inputSource: 'mic',
    nativeBandAlpha: [1,1,1,1], phases: [0,0,0,0], scrollPx: [0,0,0,0]};
  const ctx = {state, isNativeIdle: !active, pendingTrace: withTrace ? {} : null,
    dt: 1/60, traceBandSource: 0, traceBandSpeed: 0};
  vm.runInNewContext(bands, ctx);
  return [ctx.traceBandSource, ctx.traceBandSpeed, state.scrollPx[0], JSON.stringify(state)];
}
for (const [h, a, source, sign] of [[{status:'tracked', cents:-10, confidence:0.93},true,1,-1],
      [{status:'missing', confidence:0.42},true,2,1], [null,true,2,1], [null,false,0,0]]) {
  const [code, speed, dx, data] = bandSample(h,a,true);
  assert.equal(code, source);
  assert.equal(Math.sign(speed),sign);
  assert(Math.abs(dx-speed*30/60)<1e-9);
  assert.equal(data,bandSample(h,a,false)[3]);
}
assert.equal(on.events[3][10],1);
assert.equal(on.events[7][10],4);
assert.equal(on.events[9][10],0);
console.log('PASS first-band speed, tracked and fallback signs, inactive draw and accepted sequence');
