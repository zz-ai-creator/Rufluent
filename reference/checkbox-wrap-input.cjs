const isSwitch=process.argv.includes('--switch'),kind=isSwitch?'switch':'checkbox',cols=isSwitch?6:4;
const path=require('node:path'),assert=require('node:assert/strict'),utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-'+kind+'-wrap.slint');
const Probe=slint.loadFile(file,{style:'fluent',quiet:true}).Captions;
const traces=utf8.json(path.resolve(__dirname,'../.local/'+kind+'-wrap/actions.json'));
assert.equal(traces.length,72);
assert.equal(new Set(traces.map(c=>[c.lang,c.rtl,c.scheme].join('/'))).size,72);
for(const {rtl,steps,lang,label,scheme} of traces){
 const ui=new Probe({rtl,lang,label,scheme}),states=Array(cols*3).fill(false);
 let changes=0;
 assert.equal(steps.length,cols*12);
 for(const {i,x,y,checked,all} of steps){
  for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
   ui.window.dispatchEvent({type,button:'left',position:{x,y}});
  if(checked!==states[i]){
   states[i]=checked; changes++;
   assert.equal(ui.last,i);
   assert.equal(ui.current,checked);
  }
  assert.deepEqual(states,all);
  assert.equal(ui.changes,changes,JSON.stringify({rtl,i,x,y,checked,changes,actual:ui.changes,last:ui.last}));
 }
 assert.equal(changes,cols*9+(isSwitch&&!rtl?6:0));
}
console.log(cols*96*9,kind,'wrapped clicks matched');
