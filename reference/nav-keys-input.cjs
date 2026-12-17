const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,process.argv[3]?'../gallery/only-nav-provider.slint':'../gallery/only-nav-keys.slint');
const keys={PageUp:'PageUp',PageDown:'PageDown',Backspace:'Backspace',Control:'Control',Shift:'Shift',Delete:'Delete',Tab:'Tab',ArrowDown:'DownArrow',ArrowUp:'UpArrow',ArrowRight:'RightArrow',
 ArrowLeft:'LeftArrow',Space:'Space',Enter:'Return',Escape:'Escape',Home:'Home',End:'End'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const ui=new (slint.loadSource(src,file,{style:'fluent',quiet:true}).NavigationScope)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
const dir=path.resolve(__dirname,'../.local/nav-provider');
const c=JSON.parse(vmUtf8.read(path.join(dir,'keys.json')))[+process.argv[2]];
ui.small=c.small;ui.multiple=c.multiple;ui.rtl=c.rtl;ui.scheme=c.scheme;
if(!process.argv[3])ui.drawer=c.drawer;
async function test(){
 await wait(400);
 for(const [i,s] of c.steps.entries()){
  send({type:'window-active-changed',active:true});
  const seq=s.key.split('+').map(k=>ui['k'+k]);
  for(const text of seq)send({type:'key-pressed',text});

  for(const text of seq.reverse())send({type:'key-released',text});
  await wait(90);
  send({type:'window-active-changed',active:true});
  const selected=ui.group&&!ui.opened.includes(ui.group)?ui.group:ui.current;
  assert.deepEqual([ui.cursor,ui.group,ui.events,ui.opened,selected],[s.focus,s.group,s.events,s.opened,s.selected],c.id+' step '+i+' '+s.key);
 }
 console.log(c.id,c.steps.length,'keyboard transitions passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{slint.quitEventLoop()});
