const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/presence');
const Probe=slint.loadFile(path.resolve(__dirname,'../gallery/only-presence.slint'),{style:'fluent',quiet:true}).PresenceGallery;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const ui=new Probe({clock:0});
 const rows=[];
 let base=0;
 for(const c of vmUtf8.json(path.join(dir,'tests.json'))){
  ui.clock=base;ui.keys=new slint.ArrayModel(c.keys);
  for(const {time,expected} of c.steps){
   ui.clock=base+time;
   await wait(18);
   for(let k=0;k<100&&ui.busy;k++)await wait(5);
   assert(!ui.busy);
   const m=ui.entries;
   const actual=Array.from({length:m.rowCount()},(_,i)=>[m.rowData(i).key,ui.alpha(i)]);
   const ok=actual.length===expected.length&&actual.every(([key,a],i)=>expected[i][0]===key&&Math.abs(a-expected[i][1])<0.001);
   rows.push({keys:c.keys.join(''),base,time,actual,expected,ok});
  }
  base+=c.steps.at(-1).time;
 }
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(rows,null,2));
 const errors=rows.filter(r=>!r.ok);
 console.log(rows.length,'frames',errors.length,'errors',errors.map(r=>r.keys+'/'+r.time).slice(0,15));
 if(errors.length)console.log(JSON.stringify(errors[0]));
 assert.equal(rows.length,92);assert.equal(errors.length,0);
 const {themes}=vmUtf8.json(path.resolve(__dirname,'../catalog/themes.json'));
 const {resolve}=require('./variants.cjs');
 const scoped=resolve(themes,vmUtf8.json(path.resolve(__dirname,'../tokens/variants.json')));
 assert.equal(Object.keys(scoped).length,9);
 for(const [scheme,theme] of Object.values(scoped).entries()){
  const duration=parseInt(theme.durationNormal,10);
  const group=new Probe({clock:0,scheme});
  await wait(25);
  group.keys=new slint.ArrayModel(['A','C','D','E']);
  await wait(25);
  group.clock=duration/2;
  await wait(20);
  assert.equal(group.entries.rowCount(),5);
  assert.equal(group.entries.rowData(1).key,'B');
  assert(Math.abs(group.alpha(1)-0.5)<0.001);
  group.clock=duration;
  await wait(25);
  assert.equal(group.entries.rowCount(),4);
 }
 console.log('9 scoped exit durations verified');
 for(const reduced of [false,true]){
  const demo=new Probe({reduced});
  const keys=()=>{const model=demo.entries;return Array.from({length:model.rowCount()},(_,i)=>model.rowData(i).key).join('')};
  const press=i=>{
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
    demo.window.dispatchEvent({type,position:{x:80+120*i,y:180},button:'left'});
  };
  await wait(60);
  demo.window.dispatchEvent({type:'window-active-changed',active:true});
  assert.equal(keys(),'ABCDE');
  press(1);await wait(65);
  console.log('native',reduced,keys(),demo.alpha(1));
  if(!reduced){assert.equal(keys(),'ABCDE');assert(demo.alpha(1)>0&&demo.alpha(1)<1)}
  else assert.equal(keys(),'ACE');
  await wait(225);assert.equal(keys(),'ACE');
  press(0);await wait(45);press(3);await wait(50);press(2);
  await wait(270);assert.equal(keys(),'ECXA');
  press(3);await wait(265);assert.equal(keys(),'');
  const list=new slint.ArrayModel(['A','B']);
  demo.show();demo.keys=list;await wait(60);
  list.push('C');await wait(65);assert.equal(keys(),'ABC');
  list.setRowData(1,'D');await wait(285);assert.equal(keys(),'ADC');
  list.remove(0,2);await wait(285);assert.equal(keys(),'C');demo.hide();
 }
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
