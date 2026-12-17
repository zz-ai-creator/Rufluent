const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-tooltip.slint');
const dir=path.resolve(__dirname,'../.local/tooltip-themes');
const src=vmUtf8.read(file).replace('title:', 'out property <string> geometry:').replaceAll(/round\((tip\.popup-[a-z]+\/1px)\)/g,'$1');
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).TooltipExample;
const ui=new Probe();
if(process.argv.includes('--placements')){
 const tests=vmUtf8.json(path.resolve(dir,'../tooltip/tests.json'));
 const rows=[];
 for(const {id,steps,...cfg} of tests){
  Object.assign(ui,{...cfg,scheme:cfg.dark?1:0,preview:true});
  const actual=ui.geometry.split('/').slice(1).map(Number);
  for(const {box} of steps)if(box){
   const error=Math.max(...actual.map((v,i)=>Math.abs(v-box[i])));
   rows.push({id,side:cfg.side,actual,box,error});
  }
 }
 console.log(rows.length,'visible boxes',rows.filter(r=>r.error>1).length,'errors',rows.filter(r=>r.error>1).slice(0,2));
 require('node:assert/strict')(tests.length===48&&new Set(rows.map(r=>r.id)).size===48&&rows.every(r=>r.error<=1));
 return;
}
const results=vmUtf8.json(path.join(dir,'tests.json')).map(({cfg})=>{
 Object.assign(ui,cfg);
 return ui.geometry.split('/').slice(1).map(Number);
});
fs.writeFileSync(path.join(dir,'boxes.json'),JSON.stringify(results));
