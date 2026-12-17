const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-nav-menu.slint');
const keys={PageUp:'PageUp',PageDown:'PageDown',Backspace:'Backspace',Control:'Control',Shift:'Shift',Delete:'Delete',Tab:'Tab',ArrowDown:'DownArrow',ArrowUp:'UpArrow',ArrowRight:'RightArrow',
 ArrowLeft:'LeftArrow',Space:'Space',Enter:'Return',Escape:'Escape',Home:'Home',End:'End'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const ui=new (slint.loadSource(src,file,{style:'fluent',quiet:true}).NavigationMenu)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
const dir=path.resolve(__dirname,'../.local/nav-menu');
const c=vmUtf8.json(require('node:path').resolve(__dirname,'../.local/nav-menu/tests.json'))[+process.argv[2]];
ui.small=c.small;ui.rtl=c.rtl;ui.dark=c.dark;
async function test(){
 await wait(400);
 for(const [i,s] of c.steps.entries()){
  send({type:'window-active-changed',active:true});
  if(s.pointer){
   const [x,y]=s.pointer;
   for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
    send({type,position:{x,y},button:'left'});await wait(25);
   }
  }
  const seq=s.pointer?[]:s.key.split('+').map(k=>ui['k'+k]);
  for(const text of seq)send({type:'key-pressed',text});

  for(const text of seq.reverse())send({type:'key-released',text});
  await wait(85);

  assert.deepEqual([ui.cursor,ui.events,ui.expanded],[s.focus,s.events,s.expanded],c.id+' step '+i+' '+s.key);
 }
 console.log(c.id,c.steps.length,'interaction transitions passed');
}
// Keep the native event loop active without exposing a window to desktop input.
slint.runEventLoop({quitOnLastWindowClosed:false});
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
