// The display clock and direct callback delivery are modeled. The actual
// integration and ramp code below comes from app.js at replay time.
const fs=require('node:fs'), assert=require('node:assert/strict');
const source=fs.readFileSync(process.argv[2],'utf8');
const a=source.indexOf('const taperStrobeCents =');
const b=source.indexOf('const { W, H } = syncCanvasSize();',a);
assert(a>0&&b>a);
const body=source.slice(a,b);
const term='const safeBarsPerSec = MAX_BARS_PER_SEC * Math.tanh(rawBarsPerSec / MAX_BARS_PER_SEC);';
assert(body.includes(term));
const step=new Function('state','now','dt','bands',
  'const pendingTrace=false,isNativeLive=true,isNativeIdle=false,isProPaused=false,getEffectiveProCentPrecision=()=>"0.1";\n'
  +body.replace(term,term+'bands.push([safeBarsPerSec, nhPresent(state,k)]);')
  +'\nfunction nhPresent(s,k){return s.nativeHarmonics[k].status==="tracked"}');
function replay(row,side,hz){
 const state={inputSource:'mic',nativeEngineRunning:true,appMode:row.mode==='basic'?'basic':'pro',
   displayCent:0,centDiff:0,proCentSmoothed:0,proReadoutCent:0,lastProReadoutTs:0,
   nativeDisplayHarmCents:[0,0,0,0],nativeBandAlpha:[0,0,0,0],scrollPx:[0,0,0,0],phases:[0,0,0,0]};
 const dt=1/hz,trace=row.trace,last=trace.at(-1)[0];
 let j=0,live=false,prev=0;
 const result=[];
 for(let now=0;now<=last;now+=dt*1000){
   while(j<trace.length&&trace[j][0]<=now){
     const q=trace[j++];
     if(!q[1]){live=false;continue}
     state.centDiff=Math.max(-56,Math.min(56,q[side]));
     state.nativeHarmonics=q.slice(5).map(([ok,c,conf])=>({status:ok?'tracked':'missing',cents:c,confidence:conf}));
     if(!live||Math.abs(q[2]-prev)>.05){
       state.nativeDisplayHarmCents=state.nativeHarmonics.map(h=>h.status==='tracked'?h.cents:state.centDiff);
       state.displayCent=state.centDiff;
       state.proCentSmoothed=state.proReadoutCent=state.centDiff;
       state.lastProReadoutTs=now;
     }
     state.targetFreq=prev=q[2];live=true;
   }
   if(!live)continue;
   const bands=[];
   step(state,now,dt,bands);
   assert.equal(bands.length,4);
   result.push(bands.slice(0,row.mode==='basic'?2:4));
 }
 return result;
}
const records=JSON.parse(fs.readFileSync(0,'utf8'));
console.log('refresh_hz,group,mode,streams,ring_updates,tracked,fallback,changed_tracked,changed_fallback,changed_first,peak_speed_delta');
for(const rate of [60,120]){
 const groups=new Map();
 for(const r of records){
   const key=[rate,r.kind,r.mode].join(',');
   if(!groups.has(key)) groups.set(key,[0,0,0,0,0,0,0,0]);
   const n=groups.get(key);n[0]++;
   const base=replay(r,3,rate),now=replay(r,4,rate);
   assert.equal(base.length,now.length);
   base.forEach((frame,i)=>frame.forEach(([x,t],k)=>{
     const [y,s]=now[i][k];
     assert(t===s&&Number.isFinite(x)&&Number.isFinite(y));
     const distance=Math.abs(y-x);n[1]++;n[t?2:3]++;
     if(distance>1e-6){
       n[t?4:5]++;n[6]+=Number(k===0);n[7]=Math.max(n[7],distance);
     }
   }));
 }
 for(const [key,row] of groups)console.log(key+','+row.join(','));
}
