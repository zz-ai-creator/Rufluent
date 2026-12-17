const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-menu-themes.slint');
const keys={PageUp:'PageUp',PageDown:'PageDown',Backspace:'Backspace',Control:'Control',Shift:'Shift',Delete:'Delete',Tab:'Tab',ArrowDown:'DownArrow',ArrowUp:'UpArrow',ArrowRight:'RightArrow',
 ArrowLeft:'LeftArrow',Space:'Space',Enter:'Return',Escape:'Escape',Home:'Home',End:'End'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const ui=new (slint.loadSource(src,file,{style:'fluent',quiet:true}).MenuThemes)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
const dir=path.resolve(__dirname,'../.local/menu-themes');
const id=+process.argv[2],steps=JSON.parse(vmUtf8.read(path.join(dir,id+'.keys')));
const cfg=vmUtf8.json(require('node:path').resolve(__dirname,'../.local/menu-themes/'+id+'.json'));
ui.rtl=cfg.rtl;ui.scheme=cfg.scheme;
async function test(){
 await wait(120);
 for(const [i,s] of steps.entries()){
  send({type:'window-active-changed',active:true});
  for(const type of ['key-pressed','key-released'])send({type,text:ui['k'+s.key]||s.key});
  await wait(55);
  const checked=[...(ui.marked?['Grid']:[]),ui.roomy?'Roomy':'Compact'];
  assert.deepEqual([ui.cursor,ui.events,checked],[s.focus,s.events,s.checked],id+' step '+i+' '+s.key);
 }
 console.log(id,steps.length,'interaction transitions passed');
}
// Keep the native event loop active without exposing a window to desktop input.
slint.runEventLoop({quitOnLastWindowClosed:false});
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
