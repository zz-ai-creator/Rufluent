const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-drawer-focus.slint');
const keys={Backtab:"Backtab",Enter:'Return',Escape:'Escape',Shift:'Shift',Tab:'Tab'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+fields).replace('private property <string> active','out property <string> active').replace('private property <string> events','out property <string> events');
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).FocusDemo;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const dir=path.resolve(__dirname,'../.local/drawer-focus');
 const tests=vmUtf8.json(path.join(dir,'tests.json'));
 assert.equal(tests.length,8);
 const csv=['CaseId,RTL,Compact,Footerless,Key,ReactFocus,SlintFocus,ReactEvents,SlintEvents'];
 for(const backtab of [false,true])for(const c of tests){
   const ui=new Probe({rtl:c.rtl,compact:c.compact,footerless:c.footerless,reduced_motion:true});
   const send=e=>ui.window.dispatchEvent(e);
   await wait(90);
   send({type:'window-active-changed',active:true});
   for(const [i,s] of c.steps.entries()){
     const input=backtab&&s.key==='Shift+Tab'?'Backtab':s.key;
     const keys=input.split('+').map(k=>ui['k'+k]);
     for(const text of keys)send({type:'key-pressed',text});
     for(const text of keys.reverse())send({type:'key-released',text});
     await wait(65);
     assert.deepEqual([ui.active,ui.events],[s.focus,s.events],c.id+'/'+i+'/'+input);
     csv.push([c.id,c.rtl,c.compact,c.footerless,input,s.focus,ui.active,s.events,ui.events].join(','));
   }
 }
 assert.equal(csv.length,261);
 fs.writeFileSync(path.join(dir,'focus.csv'),csv.join('\n')+'\n','utf8');
 console.log('260 headless drawer keyboard states passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
