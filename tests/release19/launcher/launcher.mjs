// Rebuild Android launcher layers from the supplied vector master.
// Usage: node launcher.mjs Model110.svg out
import {readFileSync, writeFileSync, mkdirSync, mkdtempSync, rmSync} from 'node:fs';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
import {tmpdir} from 'node:os';

const [, , source, out] = process.argv;
if (!source || !out) throw Error('Usage: node launcher.mjs Model110.svg output-directory');
const svg = readFileSync(source,'utf8');
const defs = svg.match(/<defs>([\s\S]*?)<\/defs>/)?.[1];
const art = svg.match(/(<g id="shadows"[\s\S]*?)<\/svg>/)?.[1];
const waves = svg.match(/<g id="sound-waves"[^>]*>([\s\S]*?)<\/g>/)?.[1];
if (!defs || !art || !waves || !svg.includes('viewBox="0 0 2048 2048"')) {
  throw Error('Unexpected master. Check the layers and coordinate system.');
}
const root = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="2048" height="2048" viewBox="0 0 2048 2048">';
const frame = (inner, scale) => '<g transform="translate(1024 1024) scale('+scale+') translate(-1024 -1024)">'+inner+'</g>';
const layers = {
  // Paint the gradient across the bleed, preserving the original visible square.
  background: frame('<rect x="-512" y="-512" width="3072" height="3072" fill="url(#russet)"/>', 2/3),
  foreground: frame(art, .56),
  // Keep the fork distinct from the violin in themed mode. The negative spaces
  // separate crossing strokes and suggest the original bridge and tailpiece.
  monochrome: frame(`
    <mask id="cut" maskUnits="userSpaceOnUse" x="0" y="0" width="2048" height="2048">
      <rect width="2048" height="2048" fill="white"/>
      <use xlink:href="#fork" stroke="black" stroke-width="90" stroke-linejoin="round" fill="black"/>
      <path fill="black" d="M282 1715L615 1327L750 1459L388 1772Z"/>
      <path d="M734 1213L866 1343" stroke="black" stroke-width="49" stroke-linecap="round"/>
    </mask>
    <use xlink:href="#instrument-silhouette" fill="white" mask="url(#cut)"/>
    <g fill="none" stroke="white" stroke-width="40" stroke-linecap="round">
      ${waves.replace(/ stroke="#[0-9a-f]+"/g,'')}
    </g>
    <use xlink:href="#fork" fill="white" stroke="white" stroke-linejoin="round" stroke-width="15"/>`, .56),
};
const tmp = mkdtempSync(join(tmpdir(),'launcher-'));
const output = (dir, name) => {
  const folder = join(out,'res',dir);
  mkdirSync(folder,{recursive:true});
  return join(folder,name);
};
try {
  for (const [id,layer] of Object.entries(layers)) {
    const src = join(tmp,id+'.svg');
    const png = join(tmp,id+'.png');
    writeFileSync(src,root+'<defs>'+defs+'</defs>'+layer+'</svg>');
    execFileSync('inkscape',[src,'--export-width=2160','--export-filename='+png]);
    for (const [bucket,px] of Object.entries({mdpi:108,hdpi:162,xhdpi:216,xxhdpi:324,xxxhdpi:432})) {
      const path = output('drawable-'+bucket,'ic_launcher_'+id+'.png');
      const params = ['-depth','8','-strip'];
      if (id==='background') params.push('-alpha','off');
      if (id==='monochrome') params.push('-channel','RGB','-evaluate','set','100%','+channel');
      execFileSync('magick',[png,'-filter','Lanczos','-resize',String(px),...params,
        (id==='background'?'PNG24:':'PNG32:')+path]);
    }
  }
  for (const api of [26,33]) {
    const names = ['background','foreground'];
    if (api>=33) names.push('monochrome');
    const xml = ['<?xml version="1.0" encoding="utf-8"?>',
      '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">',
      ...names.map(id=>'    <'+id+' android:drawable="@drawable/ic_launcher_'+id+'" />'),
      '</adaptive-icon>',''].join('\n');
    for (const file of ['ic_launcher.xml','ic_launcher_round.xml']) {
      writeFileSync(output('mipmap-anydpi-v'+api,file),xml);
    }
  }
} finally {
  rmSync(tmp,{recursive:true,force:true});
}
