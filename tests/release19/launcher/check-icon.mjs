// Run in the directory containing res/ or pass the Android res path.
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const dir = process.argv[2] ?? 'res';
for (const api of [26,33]) {
  for (const id of ['ic_launcher','ic_launcher_round']) {
    const xml = readFileSync(join(dir,'mipmap-anydpi-v'+api,id+'.xml'),'utf8');
    for (const layer of ['foreground','background','monochrome']) {
      assert.equal(xml.includes('@drawable/ic_launcher_'+layer+'"'),api===33||layer!=='monochrome');
    }
  }
}
for (const [bucket,n] of Object.entries({mdpi:108,hdpi:162,xhdpi:216,xxhdpi:324,xxxhdpi:432})) {
  for (const id of ['background','foreground','monochrome']) {
    const png = join(dir,'drawable-'+bucket,'ic_launcher_'+id+'.png');
    const data = readFileSync(png);
    assert.equal(data.readUInt32BE(16),n);
    assert.equal(data.readUInt32BE(20),n);
    assert.equal(data[24],8);
    assert.equal(data[25],id==='background'?2:6);
    const alpha = execFileSync('magick',[png,'-alpha','extract','-depth','8','gray:-']);
    assert.equal(alpha.length,n*n);
    let radius = 0;
    for (let i=0;i<alpha.length;i++) {
      if (id==='background') assert.equal(alpha[i],255);
      else if (alpha[i]>=128) {
        radius = Math.max(radius,Math.hypot(i%n+.5-n/2,Math.floor(i/n)+.5-n/2)*108/n);
      }
    }
    if (id!=='background') assert(radius>=29 && radius<=33);
    console.log(bucket,id,n+'px',id==='background'?'opaque':radius.toFixed(3)+'dp');
  }
}
