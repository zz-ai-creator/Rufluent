const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/toast-themes');
const file=path.resolve(__dirname,'../gallery/only-toast.slint');
const source=vmUtf8.read(file).replace('private property <string> events;',`out property <string> events;
 out property <string> tab-key: Key.Tab;
 out property <string> enter-key: Key.Return;
 out property <int> closed-mask;`).replace('closed => {','closed => { root.closed-mask += [1,2,4,8,16,32][i];');
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).ToastExamples;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const cases=vmUtf8.json(path.join(dir,'tests.json')),report=[];
 assert.equal(new Set(cases.map(c=>[c.scheme,c.rtl,c.inverted].join())).size,36);
 for(const c of cases){
  const ui=new Probe({scheme:c.scheme,rtl:c.rtl,inverted:c.inverted});
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});
  send({type:'pointer-moved',position:{x:1,y:1}});
  await wait(40);
  for(const [op,log,mask] of [[6,'/Open',0],['tab_key','/Open',0],['enter_key','/Open/Undo/close',1],[11,'/Open/Undo/close/Dismiss/close',3]]){
   if(typeof op==='number'){
    const [name,x,y,w,h]=c.boxes[op];assert.equal(name,'fui-Link');
    const position={x:x+w/2,y:y+h/2};
    for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position,button:'left'});
   }else for(const type of ['key-pressed','key-released'])send({type,text:ui[op]});
   await wait(26);
   report.push({id:c.id,op,log,mask,actual:ui.events,closed:ui.closed_mask});
  }
 }
 fs.writeFileSync(path.join(dir,'input.json'),JSON.stringify(report,null,2));
 const errors=report.filter(r=>r.log!==r.actual||r.mask!==r.closed);
 console.log(report.length,'steps',errors.length,'errors',errors.slice(0,1));
 assert.equal(report.length,144);assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
