const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const wrapped=process.argv.includes('--wrap');
const slint=require('slint-ui'),dir=path.resolve(__dirname,wrapped?'../.local/list-wrap':'../.local/list-themes');
const file=path.resolve(__dirname,'../gallery/only-list.slint');
const keys={Tab:'Tab',ArrowUp:'UpArrow',ArrowDown:'DownArrow',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow',End:'End',Home:'Home',Enter:'Return',Escape:'Escape',Shift:'Shift'};
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window {out property <string> status: root.title; out property <float> measured: list.height/1px;'+Object.entries(keys).map(([k,v])=>'out property <string> k'+k+': Key.'+v+';').join('\n'));
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).ListExample;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const cases=vmUtf8.json(path.join(dir,'tests.json')),report=[];
 assert.equal(new Set(cases.map(c=>[c.scheme,c.rtl,c.mode,c.actions].join())).size,108);
 for(const c of cases){
  const ui=new Probe({wrapped,scheme:c.scheme,rtl:c.rtl,mode:c.mode,composite:c.composite,with_actions:c.actions});
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});
  send({type:'pointer-moved',position:{x:1,y:1}});
  for(const [i,s] of c.steps.entries()){
   if(s.target){
    const [x,y]=s.target;
    for(const type of s.key==='move'?['pointer-moved']:['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x,y},button:'left'});
   }else if(s.key!=='base'){
    const seq=s.key.split('+').map(k=>k==='Space'?' ':ui['k'+k]);
    for(const text of seq)send({type:'key-pressed',text});
    for(const text of seq.reverse())send({type:'key-released',text});
   }
   await wait(i===0?35:20);
   const height=s.boxes[0][4];
   const expected=['List',s.active,+s.focus,s.state,s.events,...(c.actions?[s.sub]:[])].join('/');
   report.push({height,measured:ui.measured,id:c.id,i,key:s.key,actual:ui.status,expected});
  }
 }
 fs.writeFileSync(path.join(dir,'input.json'),JSON.stringify(report,null,2));
 const errors=report.filter(r=>r.expected!==r.actual||r.height!==r.measured);
 console.log(report.length,'steps',errors.length,'errors',errors.slice(0,2));
 assert.equal(report.length,wrapped?702:18*(23+33+33+3*34));assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
