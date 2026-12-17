const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-'+process.argv[4]+'.slint');
const keys=['Return','Tab','Home','End','LeftArrow','RightArrow','UpArrow','DownArrow','Space'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title;'+keys);
const ui=new (slint.loadSource(source,file,{style:'fluent'}).AccordionGallery)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
async function click(x,y){
 const position={x,y};
 for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
  send({type,position,button:'left'}); await wait(12);
 }
}
async function key(text){
 for(const type of ['key-pressed','key-released']){send({type,text});await wait(10)}
}
function snapshot(step){
 if(process.argv[4]!=='accordion-provider'||!step.log)return;
 const m=ui.proposed;
 assert.deepEqual(Array.from({length:m.rowCount()},(_,i)=>m.rowData(i)),[...step.log.split('-').at(-1).slice(1)]);
}
async function test(){
 await wait(550);send({type:'window-active-changed',active:true});
 async function capture(frame){
  await wait(300);
  send({type:'window-active-changed',active:true});
  await wait(70);
  const file=path.resolve(__dirname,'../.local/accordion',process.argv[3]+'-'+frame);
  fs.writeFileSync(file,ui.trace);
  for(let i=0;fs.existsSync(file);i++){assert(i<400);await wait(15)}
 }
 send({type:'pointer-moved',position:{x:2,y:2}});
 await capture('base');
 for(const [index,step] of c.steps.entries()){
  await key(ui['k'+step.key.replace(/^Arrow(.+)$/,'$1Arrow').replace('Enter','Return')]);
  await wait(40);
  assert.equal(ui.trace,['Accordion',step.focus,step.log,step.open].join('/'),step.key);
  snapshot(step);
  if(index===3)await capture('middle');
  if(index===5)await capture('expanded');
 }
 await capture('final');
 for(const step of c.pointer){
  await click(step.x,step.y);await wait(270);
  snapshot(step);
  assert.deepEqual(ui.trace.split('/').slice(2),[step.log,step.open]);
 }
 await capture('clicked');
}
const c=vmUtf8.json(require('node:path').resolve(__dirname,'../.local/accordion/tests.json'))[+process.argv[2]];
for(const name of ['dark','rtl','multiple','collapsible','circular'])ui[name]=c[name];
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
