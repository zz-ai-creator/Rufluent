const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-table-resize.slint');
const keys=['Tab','F2','LeftArrow','RightArrow','Escape','Shift'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title; out property <int> outline:table.outlined;'+keys);
const ui=new (slint.loadSource(source,file,{style:'fluent'}).TableResizeExample)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
const dir=path.resolve(__dirname,'../.local/table-resize');
const c=JSON.parse(vmUtf8.read(path.join(dir,'tests.json')))[+process.argv[2]];
ui.rtl=c.rtl;ui.dark=c.dark;ui.auto=c.auto;
async function pointer(type,x,y){
 send({type,position:{x,y},button:'left'});await wait(32);
}
async function key(text){
 for(const type of ['key-pressed','key-released']){send({type,text});await wait(40)}
}
async function test(){
 await wait(550);send({type:'window-active-changed',active:true});
 async function capture(frame,title){
  await wait(220);
  assert.equal(ui.trace,title);
  if(c.steps[frame].focus==='fui-TableHeaderCell__button')assert.equal(ui.outline,0);
  const file=path.join(dir,process.argv[3]+'-'+frame);
  fs.writeFileSync(file,ui.trace);
  for(let i=0;fs.existsSync(file);i++){assert(i<400);await wait(15)}
 }
 await pointer('pointer-moved',2,2);
 for(const [i,step] of c.steps.entries()){
  send({type:'window-active-changed',active:true});
  if(step.key==='drag'){
   const [x,y,dest]=step.drag;
   await pointer('pointer-moved',x,y);await pointer('pointer-pressed',x,y);
   await pointer('pointer-moved',dest,y);await pointer('pointer-released',dest,y);
   await pointer('pointer-moved',2,2);
  }else if(step.key!=='base'){
   const shift=step.key.startsWith('Shift+');
   if(shift)send({type:'key-pressed',text:ui.kShift});
   await key(ui['k'+step.key.replace('Shift+','').replace(/^Arrow(.+)$/,'$1Arrow')]);
   if(shift)send({type:'key-released',text:ui.kShift});
  }
  await capture(i,['Table',...step.widths,step.sorts,step.focus==='fui-TableResizeHandle'?0:-1].join('/'));
 }
}
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
