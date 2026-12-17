const utf8=require('../tools/utf8.cjs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const {Probe}=slint.loadFile(path.join(__dirname,'nav-control.slint'),{style:'fluent'});
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function checkIndex(){
 const file=path.join(__dirname,'nav-control.slint');
 const source=`import { RNavProvider, NavKind } from "../base/nav.slint";
 export component Groups inherits Window {
   in-out property <[string]> values <=> nav.open-categories;
   out property <bool> updating: nav.updating;
   out property <string> events;
   public function has(v:string) -> bool { return nav.is-open(v); }
   public function flip(v:string) {
     nav.entries = [{kind:NavKind.category,link:{value:v}}];
     nav.toggle(0);
   }
   nav := RNavProvider {
     category-toggle(v,on) => { root.events += (on ? "+" : "-") + v + ";"; }
   }
 }`;
 const {Groups}=slint.loadSource(source,file,{style:'fluent',quiet:true});
 const ui=new Groups();
 const items=Array.from({length:25},(_,i)=>'组/'+(i*7%25));
 const expected=[];
 async function check(){
   ui.window.dispatchEvent({type:'pointer-moved',position:{x:1,y:1}});
   await wait(100);
   assert.deepEqual(Array.from(ui.values),expected);
   for(const id of items)assert.equal(ui.has(id),expected.includes(id),id);
 }
 for(const v of items){ui.flip(v);expected.push(v)}
 await check();
 for(const v of [items[2],items[24],items[0]]){
   ui.flip(v);expected.splice(expected.indexOf(v),1);
   await check();
 }
 const model=new slint.ArrayModel(expected.slice());
 ui.values=model;
 await check();
 model.setRowData(2,items[0]);expected[2]=items[0];
 await check();
 const swap=new Groups();
 swap.values=new slint.ArrayModel(items.slice());
 swap.window.dispatchEvent({type:'pointer-moved',position:{x:1,y:1}});
 await wait(100);
 const fresh=items.slice();fresh[5]='replacement';
 swap.values=new slint.ArrayModel(fresh);
 swap.flip('replacement');
 await wait(100);
 assert.deepEqual(Array.from(swap.values),fresh.filter(id=>id!=='replacement'));
 console.log('25 ordered categories, deletion and external replacement passed');
 for(const n of [31,32,33,65,129]){
   const probe=new Groups();
   const ids=Array.from({length:n},(_,i)=>'组/'+(i*7%n));
   const order=ids.slice();
   const sourceModel=new slint.ArrayModel(order.slice());
   probe.values=sourceModel;
   const tick=()=>probe.window.dispatchEvent({type:'pointer-moved',position:{x:1,y:1}});
   tick();
   let log='';
   async function verify(){
     tick();
     for(let tries=0;tries<250&&probe.updating;tries++)await wait(10);
     assert.equal(probe.updating,false,'pending '+n);
     assert.equal(probe.events,log,'events '+n);
     await wait(100);
     assert.deepEqual(Array.from(probe.values),order,'order '+n);
     for(const id of [...ids,...order])assert.equal(probe.has(id),order.includes(id),id);
   }
   function press(v){
     probe.flip(v);
     const i=order.indexOf(v);
     log+=(i<0?'+':'-')+v+';';
     if(i<0)order.push(v);else order.splice(i,1);
   }
   for(const i of [n-1,0,1,n-1,1,2,2,0])press(ids[i]);
   await verify();
   const replacement=new slint.ArrayModel(order.reverse().slice());
   probe.values=replacement;
   tick();
   const last=order.at(-1);
   press(last);press(last);
   await verify();
   if(n>=32){
     const target=order.at(-2);
     probe.flip(target);
     const reordered=order.slice(3).concat(order.slice(0,3));
     probe.values=new slint.ArrayModel(reordered.slice());
     order.splice(0,order.length,...reordered.filter(id=>id!==target));
     log+='-'+target+';';
     await verify();
   }
   console.log(n,'rapid toggles and model reorder passed');
 }
}
async function run(){
 await checkIndex();
 const tests=utf8.json(path.resolve(__dirname,'../.local/nav-edge/control.json'));
 assert.equal(tests.length,20);
 for(const [id,{steps,...cfg}] of tests.entries()){
  assert.equal(steps.length,id>=16?9:8);
  const ui=new Probe(cfg);
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  await wait(120);
  for(const {point,state,label} of steps){
   if(label==="single"||label==="multi")ui.multiple=label==="multi";
   if(point)for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
    ui.window.dispatchEvent({type,position:point,button:'left'});
    await wait(20);
   }
   await wait(40);
   assert.deepEqual([Array.from(ui.opened).join(""),ui.current,ui.category,ui.events],state,id+'/'+label);
  }
 }
 console.log('20 combinations, 164 states passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
