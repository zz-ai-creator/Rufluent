const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-drawer-nested.slint');
const keys={Enter:'Return',Escape:'Escape',Shift:'Shift',Tab:'Tab'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).NestedDrawers;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const dir=path.resolve(__dirname,'../.local/drawer-nested');
 const tests=vmUtf8.json(path.join(dir,'tests.json'));
 assert.equal(tests.length,8);
 assert.equal(new Set(tests.map(c=>[c.rtl,c.alert,c.footer].join('/'))).size,8);
 let count=0;
 const errors=[];
 for(const c of tests){
   assert.equal(c.steps[3].depth,2);
   assert.equal(c.steps[12].depth,c.alert?2:1);
   assert.equal(c.steps.at(-1).depth,0);
   const ui=new Probe({rtl:c.rtl,alert:c.alert,footer:c.footer,reduced_motion:true});
   const send=e=>ui.window.dispatchEvent(e);
   await wait(100);
   send({type:'window-active-changed',active:true});
   for(const [i,s] of c.steps.entries()){
     if(s.key==='backdrop'){
       const position={x:c.rtl?650:110,y:210};
       for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position,button:'left'});
     }else{
       const keys=s.key.split('+').map(k=>ui['k'+k]);
       for(const text of keys)send({type:'key-pressed',text});
       for(const text of keys.reverse())send({type:'key-released',text});
     }
     await wait(65);
     const actual=[ui.active,ui.events,ui.depth],expected=[s.focus,s.events,s.depth];
     if(JSON.stringify(actual)!==JSON.stringify(expected))errors.push([c.id,i,s.key,actual,expected]);
     count++;
   }
 }
 console.log(count,errors.length);
 for(const e of errors.slice(0,6))console.log(JSON.stringify(e));
 assert.equal(count,148);assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
