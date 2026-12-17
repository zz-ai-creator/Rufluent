const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-teaching.slint');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> tabkey:Key.Tab; out property <string> enterkey:Key.Return; out property <string> escape:Key.Escape;');
const ui=new (slint.loadSource(source,file,{style:'fluent'}).TeachingDemo)();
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
 await click(340,76);assert(!ui.expanded);
 await click(210,30);assert(ui.expanded);assert.equal(ui.part,'close');
 for(const part of ['primary','secondary','close','primary']){
  await key(ui.tabkey);assert.equal(ui.part,part);
 }
 await key(ui.enterkey);assert(ui.expanded);assert.equal(ui.result,'primary');
 await click(300,180);assert.equal(ui.result,'secondary');assert(!ui.expanded);
 await click(210,30);await key(ui.escape);assert(!ui.expanded);
 await click(210,30);await click(24,300);assert(!ui.expanded);
 ui.single=true;await click(210,30);await click(300,180);assert(!ui.expanded);assert.equal(ui.result,'primary');
 console.log('Dismiss, reopen, Tab cycle, Enter, secondary, Escape and outside passed');
}
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
