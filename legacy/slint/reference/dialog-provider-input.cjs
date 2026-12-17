const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-dialog-v9.slint');
const keys={Enter:'Return',Escape:'Escape',Shift:'Shift',Tab:'Tab'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).Demo;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const report=[];
 // The default retention policy must never activate an invisible action.
 for(const mode of [0,1,2]){
  const ui=new Probe({reduced_motion:true,mode,keep:true});
  const send=e=>ui.window.dispatchEvent(e);
  await wait(75);send({type:'window-active-changed',active:true});
  for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
    send({type,position:{x:64,y:32},button:'left'});await wait(30);
  }
  for(const text of [ui.kTab,ui.kEscape,ui.kEnter]){
    await wait(75);
    send({type:'key-pressed',text});send({type:'key-released',text});
  }
  await wait(75);
  assert.deepEqual([ui.events,ui.opened],['OpenescapeKeyDownOpen',true]);
 }
 for(const c of [...vmUtf8.json(require('node:path').resolve(__dirname,'../.local/dialog-v9/tests.json')),...vmUtf8.json(require('node:path').resolve(__dirname,'../.local/dialog-provider/tests.json'))]){
  if(process.argv.includes('--quick')&&(!c.keep||c.controlled))continue;
  const extended='controlled' in c;
  const ui=new Probe({reduced_motion:true,mode:['modal','alert','non-modal'].indexOf(c.mode),dark:!!c.dark,rtl:!!c.rtl,start:!!c.start,controlled:!!c.controlled,keep:!!c.keep,retain_keyboard:!!c.keep,prevent:extended});
  const send=e=>ui.window.dispatchEvent(e);
  await wait(75);send({type:'window-active-changed',active:true});
  for(const [i,s] of c.steps.entries()){
   if(Array.isArray(s.key)){
    const [x,y]=s.key;
    for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
     send({type,position:{x,y},button:'left'});await wait(15);
    }
   }else if(typeof s.key==='object'){
    if('external' in s.key){ui.external_open=s.key.external;send({type:'pointer-moved',position:{x:1,y:1}})}
    if('prevent' in s.key)ui.prevent=s.key.prevent;
   }else{
    const seq=s.key.split('+').map(k=>ui['k'+k]||k);
    for(const text of seq)send({type:'key-pressed',text});
    for(const text of seq.reverse())send({type:'key-released',text});
   }
   await wait(55);
   const expected=[s.open,s.mounted??s.open,s.events,s.focus],actual=[ui.opened,ui.mounted,ui.events,ui.focused];
   report.push({extended,id:c.id,i,key:s.key,expected,actual});
  }
 }
 assert.equal(report.length,process.argv.includes('--quick')?36:319);
 if(!process.argv.includes('--quick'))fs.writeFileSync(path.resolve(__dirname,'../.local/dialog-provider/results.json'),JSON.stringify(report,null,2));
 const errors=report.filter(r=>JSON.stringify(r.actual)!==JSON.stringify(r.expected));
 console.log("state errors",errors.filter(r=>r.expected.slice(0,3).join()!==r.actual.slice(0,3).join()).length);
 console.log(report.length,'states',errors.length,'errors');if(errors.length)console.log(errors.slice(0,3));
 assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
