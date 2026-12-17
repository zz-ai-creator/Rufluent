const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-radio-provider.slint');
const cases=vmUtf8.json(require('node:path').resolve(__dirname,'../.local/radio-provider/keys.json'));
if(!process.argv[2]){
 for(let i=0;i<cases.length;i++)require('child_process').execFileSync(process.execPath,[__filename,String(i)],{stdio:'inherit',windowsHide:true});
 process.exit(0);
}
const testCase=cases[Number(process.argv[2])];
const keys=['Tab','LeftArrow','RightArrow','UpArrow','DownArrow','Space'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+keys);
const ui=new (slint.loadSource(source,file,{style:'fluent'}).Choices)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
async function click(x,y){
 const position={x,y};
 for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
  send({type,position,button:'left'}); await wait(45);
 }
}
async function key(text){
 for(const type of ['key-pressed','key-released']){send({type,text});await wait(40)}
}
async function test(){
 await wait(550);send({type:'window-active-changed',active:true});
 assert(!ui.valid);
 ui.reverse=testCase.reverse;ui.controlled=testCase.controlled;ui.value='day';await wait(80);assert(ui.valid);
 for(const step of testCase.steps){
  await key(ui['k'+step.key.replace(/^Arrow(.+)$/,'$1Arrow')]);
  assert.deepEqual([ui.active,ui.value,ui.events],[step.active,step.value,step.events],step.key);
 }
 if(!ui.controlled){
  const x=ui.reverse?390:32;
  await click(x,32);assert.equal(ui.value,'day');
  const before=ui.events;
  await click(x,32);await click(x,80);assert.equal(ui.events,before);
  ui.disabled=true;await wait(40);await click(ui.reverse?190:228,32);assert.equal(ui.events,before);
 }
 console.log('React trace matched',testCase.reverse,testCase.controlled);
}
// Dispatch directly to the hidden Slint window without activating the desktop.
slint.runEventLoop({quitOnLastWindowClosed:false});
test().then(()=>process.exit(0),e=>{console.error(e);process.exit(1)});
