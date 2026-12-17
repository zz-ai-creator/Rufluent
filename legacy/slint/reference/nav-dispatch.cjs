const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-nav.slint');
const dir=path.resolve(__dirname,'../.local/nav');
const test=utf8.json(path.join(dir,'tests.json'))[Number(process.argv[2])];
const keys={Tab:'Tab',ArrowDown:'DownArrow',Enter:'Return',Space:'Space'};
const props=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+':Key.'+key+';').join(' ');
const src=utf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title;'+props);
const ui=new (slint.loadSource(src,file,{style:'fluent',quiet:true}).Navigation)();
for(const key of ['dark','rtl','small','multiple'])ui[key]=test[key];
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const send=e=>ui.window.dispatchEvent(e);
const pointer=(type,x,y)=>send({type,position:{x,y},button:'left'});
async function run(){
 await wait(350);
 send({type:'window-active-changed',active:true});
 pointer('pointer-moved',2,2);
 for(const step of test.steps){
  if(Array.isArray(step.key)){
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])pointer(type,...step.key);
   pointer('pointer-moved',2,2);
  }else if(step.key){
   assert(Object.hasOwn(keys,step.key));
   const text=ui['k'+step.key];
   send({type:'key-pressed',text});
   send({type:'key-released',text});
  }
  const expected=['Nav',step.focus,step.events,step.current,step.open].join('/');
  await wait(30);
  for(let i=0;i<30&&ui.trace!==expected;i++)await wait(15);
  assert.equal(ui.trace,expected);
  if(!step.frame)continue;
  await wait(['tools','closed','again','view'].includes(step.frame)?350:180);
  const marker=path.join(dir,process.argv[3]+'-'+step.frame);
  fs.writeFileSync(marker,expected);
  for(let i=0;fs.existsSync(marker);i++){assert(i<400);await wait(15)}
 }
}
ui.show();slint.runEventLoop();
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
