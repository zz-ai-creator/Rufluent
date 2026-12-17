const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-popover.slint');
const keys={ContextMenu:"Menu",F10:"F10",Space:"Space",Enter:'Return',Escape:'Escape',Shift:'Shift',Tab:'Tab'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).PopExample;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const report=[];
 for(const c of vmUtf8.json(require('node:path').resolve(__dirname,'../.local/popover-provider/tests.json'))){
  const ui=new Probe({controlled:c.controlled,no_focus:c.noFocus,rtl:c.rtl,delay:c.delay,scroll:c.scroll,mode:c.mode});
  const send=e=>ui.window.dispatchEvent(e);
  await wait(65);send({type:'window-active-changed',active:true});
  for(const [i,s] of c.steps.entries()){
   const op=s.op;
   if(typeof op==='boolean'){ui.external=op;}
   else if(op==='Shift+F10'||Object.hasOwn(keys,op)){
    const chord=op.split('+').map(k=>ui['k'+k]);
    for(const text of chord)send({type:'key-pressed',text});
    for(const text of chord.reverse())send({type:'key-released',text});
   }else if(op!=='wait'){
    const [x,y]=op==='panel'?[c.rtl?280:230,110]:['enter','context','click'].includes(op)?[240,48]:[12,12];
    send({type:'pointer-moved',position:{x,y}});
    if(op==='scroll')send({type:'pointer-scrolled',position:{x,y},deltaX:0,deltaY:-90});
    if(['outside','click','context'].includes(op)){
     for(const type of ['pointer-pressed','pointer-released'])send({type,position:{x,y},button:op==='context'?'right':'left'});
    }
   }
   await wait(s.ms);
   const actual=[ui.opened,ui.focused,ui.events],expected=[s.open,s.focus,s.events.map(([k,v])=>k+(v?'+':'-')).join('')];
   report.push({mode:c.mode,scroll:c.scroll,noFocus:c.noFocus,controlled:c.controlled,rtl:c.rtl,i,op,actual,expected});
  }
 }
 fs.writeFileSync(path.resolve(__dirname,'../.local/popover-provider/results.json'),JSON.stringify(report,null,2));
 const errors=report.filter(r=>JSON.stringify(r.actual)!==JSON.stringify(r.expected));
 console.log(report.length,'states',errors.length,'errors');if(errors.length)console.log(errors.slice(0,2));
 assert.equal(report.length,284);
 assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
