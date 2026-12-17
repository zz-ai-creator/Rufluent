const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-tour.slint');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> tabkey:Key.Tab; out property <string> enterkey:Key.Return; out property <string> right:Key.RightArrow; out property <string> left:Key.LeftArrow; out property <string> home:Key.Home; out property <string> end:Key.End;');
const ui=new (slint.loadSource(source,file,{style:'fluent'}).TourDemo)();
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
 await click(110,169);assert(!ui.expanded);assert.equal(ui.result,'Workspace');
 await click(210,30);await click(300,169);assert.equal(ui.page,1);
 await click(110,169);assert.equal(ui.page,0);
 await click(220,169);assert.equal(ui.page,2);
 await click(300,169);assert(!ui.expanded);assert.equal(ui.result,'Sharing');
 ui.page=0;await click(210,30);
 for(const rtl of [false,true]){
  ui.rtl=rtl;
  await key(ui.tabkey);assert.equal(ui.current,0);
  await key(ui.tabkey);assert.equal(ui.dot,0);
  for(const [k,i] of [['right',rtl?0:1],['left',rtl?1:0],['end',2],['home',0]]){
   await key(ui[k]);assert.equal(ui.dot,i,k);assert.equal(ui.page,0);
  }
  await key(ui.tabkey);assert.equal(ui.current,2);
  await key(ui.tabkey);assert.equal(ui.current,-1);
 }
 await key(ui.tabkey);await key(ui.tabkey);await key(ui.left);await key(ui.enterkey);assert.equal(ui.page,1);
 ui.rtl=false;ui.page=0;ui.media=true;await wait(160);
 for(const [index,height] of [283,342,454].entries()){
  assert.equal(ui.page,index);assert.equal(ui.panel_height,height);
  await click(303,48+height-33);
 }
 assert(!ui.expanded);assert.equal(ui.result,'Sharing');
 console.log('Media size and moving footer hit tests passed');
 console.log('Skip, Next, Back, direct selection, Finish and Tab cycle passed');
}
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
