const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-tree-provider.slint');
const ui=new (slint.loadFile(file,{style:'fluent',quiet:true}).Forest)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
async function click(x,y){
 send({type:'window-active-changed',active:true});
 for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
  send({type,position:{x,y},button:'left'});await wait(35);
 }
}
async function run(){
 await wait(350);
 for(const rtl of [false,true]){
  ui.rtl=rtl;await wait(100);
  const hit=async(x,row,last)=>{await click(rtl?360-x:x,36+row*34);assert.equal(ui.last,last)};
  await hit(154,2,'leaf');
  await hit(154,1,'custom');
  await hit(108,2,'leaf');assert(ui.marked);
  await hit(60,3,'inner-check');assert(ui.marked);
  await hit(154,3,'inner-file');
  await hit(60,4,'end');assert(!ui.marked);
  await hit(154,0,'folder');assert(!ui.expanded);
  await hit(154,0,'folder');assert(ui.expanded);
 }
 console.log('16 pointer actions passed');
}
ui.show();slint.runEventLoop();
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
