const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-swatch'+(process.argv[4]==='provider'?'-provider':'-grid')+'.slint');
const keys=['Return','Tab','Space','UpArrow','DownArrow','LeftArrow','RightArrow','Home','End'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title; out property <bool> visible-focus: picker.show-focus;'+keys);
const ui=new (slint.loadSource(source,file,{style:'fluent'}).Swatches)();
const keysOnly=process.argv.includes('--keys-only');
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
const dir=path.resolve(__dirname,'../.local/',process.argv[4]==='provider'?'swatch-provider':'swatch-grid');
const c=JSON.parse(vmUtf8.read(path.join(dir,'tests.json')))[+process.argv[2]];
if(process.argv[4]==='provider')ui.scheme=c.scheme;else ui.dark=c.dark;
ui.rtl=c.rtl;ui.scale=['extra-small','small','medium','large'].indexOf(c.size);
async function key(text){
 for(const type of ['key-pressed','key-released']){send({type,text});await wait(16)}
}
async function test(){
 await wait(550);send({type:'window-active-changed',active:true});
 async function capture(frame){
  await wait(160);
  if(frame==='final'){
   if(!ui.visible_focus){
    console.log('Window deactivated during keyboard capture',c.id);
    send({type:'window-active-changed',active:true});await wait(90);
   }
   assert.equal(ui.visible_focus,true,'Expected keyboard focus before capture');
  }
  const file=path.join(dir,process.argv[3]+'-'+frame);
  fs.writeFileSync(file,ui.trace);
  for(let i=0;fs.existsSync(file);i++){assert(i<400);await wait(15)}
 }
 send({type:'pointer-moved',position:{x:2,y:2}});
 if(!keysOnly)await capture('base');
 for(const step of c.steps){
  const k=step.key==='Enter'?'Return':step.key.replace(/^Arrow(.+)$/,'$1Arrow');
  await key(ui['k'+k]);
  assert.equal(ui.trace,['Swatch',step.focus,step.events.join(''),step.checked[0]].join('/'),k+' '+ui.trace);
 }
 send({type:'window-active-changed',active:true});
 if(keysOnly){console.log(c.id,c.steps.length);return}
 await capture('final');
 for(const click of c.clicks){
  const [,x,y,w,h]=c.boxes[click.index],position={x:x+w/2,y:y+h/2};
  for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
   send({type,position,button:'left'});await wait(20);
  }
  assert.deepEqual(ui.trace.split('/').slice(2),[click.events.join(''),click.checked[0]]);
 }
 send({type:'pointer-moved',position:{x:1,y:1}});
 await capture('clicked');
}
if(!keysOnly)ui.show();
slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
