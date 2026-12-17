const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-table-provider.slint');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> tab: Key.Tab; out property <string> enter: Key.Return;');
const ui=new (slint.loadSource(source,file,{style:'fluent'}).TableExamples)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const send=event=>ui.window.dispatchEvent(event);
async function key(text){
 for(const type of ['key-pressed','key-released']){send({type,text});await wait(50)}
}
async function click(x){
 for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
  send({type,position:{x,y:32},button:'left'});await wait(35);
 }
}
async function test(){
 await wait(300);send({type:'window-active-changed',active:true});
 const check=(n,col,current)=>assert.deepEqual([ui.requests,ui.requested,ui.sorted],[n,col,current]);
 await click(310);check(0,-1,-1);
 await click(100);check(1,0,-1);
 ui.apply_sort(0);check(1,0,0);
 await key(ui.tab);await key(ui.enter);check(2,2,0);
 ui.controlled=false;
 await click(510);check(3,2,2);
 ui.rtl=true;await wait(70);
 await click(510);check(4,0,0);
 console.log('Masked column, controlled sort, keyboard and RTL passed');
}
ui.controlled=true;ui.comparable=new slint.ArrayModel([true,false,true]);
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
