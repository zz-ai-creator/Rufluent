const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-popover.slint');
const keys={Backtab:'Backtab',Enter:'Return',Escape:'Escape',Shift:'Shift',Tab:'Tab'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).PopExample;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const tests=vmUtf8.json(path.resolve(__dirname,'../.local/popover-provider/trap.json'));
 assert.equal(tests.length,16);
 const errors=[];
 let count=0;
 for(const backtab of [false,true])for(const [id,c] of tests.entries()){
  const ui=new Probe({mode:'click',controlled:c.controlled,trap:true,dual:c.dual,outside:c.outside,no_focus:c.noFocus});
  const send=e=>ui.window.dispatchEvent(e);
  await wait(100);send({type:'window-active-changed',active:true});
  for(const [i,s] of c.steps.entries()){
   if(s.op==='open'||s.op==='close')ui.external=s.op==='open';
   else if(s.op.startsWith('focus:'))ui.focus_target(s.op.slice(6));
   else {
     const keys=(backtab&&s.op==='Shift+Tab'?'Backtab':s.op).split('+').map(k=>ui['k'+k]);
     for(const text of keys)send({type:'key-pressed',text});
     for(const text of keys.reverse())send({type:'key-released',text});
   }
   await wait(60);
   const actual=[ui.opened,ui.focused,ui.events],expected=[s.open,s.focus,s.events.map(([k,v])=>k+(v?'+':'-')).join('')];
   if(JSON.stringify(actual)!==JSON.stringify(expected))errors.push({backtab,id,i,op:s.op,actual,expected});
   count++;
  }
 }
 console.log(count,errors.length,JSON.stringify(errors.slice(0,8)));
 assert.equal(count,440);
 assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
