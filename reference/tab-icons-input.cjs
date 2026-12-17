const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-tab-icons.slint');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title;');
const ui=new (slint.loadSource(source,file,{style:'fluent'}).Tabs)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
async function test(){
 await wait(400);send({type:'window-active-changed',active:true});
 const point=index=>{
  if(index<0)return {x:1,y:1};
  const [,x,y,w,h]=c.boxes[index];
  return {x:Math.round(x+w/2),y:Math.round(y+h/2)};
 };
 const pointer=(type,index)=>send({type,position:point(index),button:'left'});
 async function capture(frame,delay=65){
  await wait(delay);
  const selected=['moving','selected'].includes(frame);
  assert.equal(ui.trace,selected?'Tabs/Edit/Edit/Edit':'Tabs/Home//Home');
  const file=path.resolve(__dirname,'../.local/tab-icons',process.argv[3]+'-'+frame);
  fs.writeFileSync(file,ui.trace);
  for(let i=0;fs.existsSync(file);i++){assert(i<400);await wait(15)}
 }
 pointer('pointer-moved',-1);await capture('base');
 for(const index of [0,6,10,14]){
  pointer('pointer-moved',index);await capture('hover'+index);
  pointer('pointer-pressed',index);await capture('press'+index);
  pointer('pointer-moved',-1);pointer('pointer-released',-1);
  await wait(32);assert.equal(ui.trace,'Tabs/Home//Home');
 }
 pointer('pointer-moved',2);pointer('pointer-pressed',2);pointer('pointer-released',2);
 pointer('pointer-moved',-1);
 await capture('moving',45);await capture('selected',370);
}
const c=vmUtf8.json(require('node:path').resolve(__dirname,'../.local/tab-icons/tests.json'))[+process.argv[2]];
ui.dark=c.dark;ui.vertical=c.vertical;ui.rtl=c.rtl;ui.scale=['small','medium','large'].indexOf(c.size);ui.auto_select=c.auto;
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
