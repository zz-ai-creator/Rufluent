const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-message'+(process.argv[4]==='provider'?'-provider':'-bar')+'.slint');
const keys=['Return','Tab','Space'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title;'+keys);
const ui=new (slint.loadSource(source,file,{style:'fluent'}).MessageGallery)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
const dir=path.resolve(__dirname,'../.local/',process.argv[4]==='provider'?'message-provider':'message-bar');
const c=JSON.parse(vmUtf8.read(path.join(dir,'tests.json')))[+process.argv[2]];
if(process.argv[4]==='provider')ui.scheme=c.scheme;else ui.dark=c.dark;
ui.rtl=c.rtl;
async function key(text){
 for(const type of ['key-pressed','key-released']){send({type,text});await wait(40)}
}
async function test(){
 await wait(550);send({type:'window-active-changed',active:true});
 async function capture(frame){
  await wait(160);
  const file=path.join(dir,process.argv[3]+'-'+frame);
  fs.writeFileSync(file,ui.trace);
  for(let i=0;fs.existsSync(file);i++){assert(i<400);await wait(15)}
 }
 send({type:'pointer-moved',position:{x:2,y:2}});
 await capture('base');
 for(const [i,events] of c.steps.entries()){
  await key(ui.kTab);
  if(i===0)await capture('focus');
  await key(i%2?ui.kSpace:ui.kReturn);
  assert.equal(ui.trace,'Message/'+events);
 }
 for(const x of [40,c.boxes[0].at(-1)[1]+12]){
  for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
   send({type,position:{x,y:34},button:'left'});await wait(30);
  }
 }
 assert.equal(ui.trace,'Message/'+c.last);
}
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
