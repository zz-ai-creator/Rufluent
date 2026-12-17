const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-grid-provider.slint');
const ui=new (slint.loadFile(file,{style:'fluent'}).IdentityGrid)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
const dir=path.resolve(__dirname,'../.local/grid-provider');
const c=JSON.parse(vmUtf8.read(path.join(dir,'tests.json')))[+process.argv[2]];
ui.rtl=c.rtl;ui.scheme=c.scheme;
async function click([x,y]){
 for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
  send({type,position:{x,y},button:'left'});await wait(35);
 }
 send({type:'pointer-moved',position:{x:1,y:1}});
}
async function test(){
 await wait(550);send({type:'window-active-changed',active:true});
 async function capture(frame,title){
  await wait(160);
  assert.equal("Identity/"+ui.state,title);
  const file=path.join(dir,process.argv[3]+'-'+frame);
  fs.writeFileSync(file,title);
  for(let i=0;fs.existsSync(file);i++){assert(i<400);await wait(15)}
 }
 for(const [i,s] of c.steps.entries()){
  if(s.pointer)await click(s.pointer);
  else {ui.swap=s.swap;ui.removed=s.removed}
  await capture(i,'Identity/'+s.state);
 }
 ui.controlled=true;
 await click(c.steps[2].pointer);
 assert.equal(ui.requested,'user');assert.equal(ui.sorted,'doc');
}
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
