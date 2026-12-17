const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-rating-provider.slint');
const ui=new (slint.loadFile(file,{style:'fluent'}).RatingProviders)();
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
 const move=async x=>{send({type:'pointer-moved',position:{x,y:18}});await wait(75)};
 assert.equal(ui.preview,3.5);
 await move(24);assert.equal(ui.preview,.5);
 await click(24,18);assert.equal(ui.current,.5);
 await key(ui.next);assert.equal(ui.current,1);
 ui.controlled=true;await click(159,18);assert.equal(ui.requested,5);assert.equal(ui.current,1);
 ui.enabled=false;await click(65,18);assert.equal(ui.requested,5);assert.equal(ui.preview,1);
 ui.enabled=true;ui.controlled=false;ui.rtl=true;await wait(80);
 await click(24,18);assert.equal(ui.current,5);
 await key(ui.next);assert.equal(ui.current,4.5);
 ui.interactive=false;await wait(60);await click(122,18);assert.equal(ui.current,4.5);assert.equal(ui.preview,4.5);
 console.log('Rating provider events passed');
}
// Dispatch directly to the hidden Slint window without activating the desktop.
slint.runEventLoop({quitOnLastWindowClosed:false});
test().then(()=>process.exit(0),e=>{console.error(e);process.exit(1)});
