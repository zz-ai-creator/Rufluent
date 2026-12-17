const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const mode=process.argv[4],suffix=mode==='standard'?'':'-'+mode;
assert(['standard','provider','icons'].includes(mode));
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-breadcrumb'+suffix+'.slint');
const keys=['Return','Tab','Space'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title;'+keys);
const ui=new (slint.loadSource(source,file,{style:'fluent'}).BreadcrumbGallery)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
const dir=path.resolve(__dirname,'../.local/','breadcrumb'+suffix);
const c=JSON.parse(vmUtf8.read(path.join(dir,'tests.json')))[+process.argv[2]];
if(suffix)ui.scheme=c.scheme;else ui.dark=c.dark;
ui.rtl=c.rtl;
async function key(text,index){
 for(const type of ['key-pressed','key-released']){
  send({type,text});await wait(40);
  const count=type==='key-pressed'?c.pressed[index]:c.steps[index][1];
  // Do not dispatch the next edge until the previous activation is observed.
  // A missed activation times out, duplicate or premature activation fails.
  for(let n=0;n<25&&Number(ui.trace.split('/')[1])<count;n++)await wait(10);
  assert.equal(Number(ui.trace.split('/')[1]),count,c.keys[index]+' '+type+' '+index+' '+ui.trace);
 }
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
 for(const [i,k] of c.keys.entries()){
  await key(ui['k'+(k==='Enter'?'Return':k)],i);
  const [label,count,size]=c.steps[i];
  const prefix='Breadcrumb/'+count+'/'+label+'/'+size+'/';
  // FocusScope can deliver focus-gained on the next event-loop iteration.
  if(k==='Tab')for(let n=0;n<20&&!ui.trace.startsWith(prefix);n++)await wait(10);
  assert(ui.trace.startsWith(prefix),i+' '+k+' expected '+prefix+' observed '+ui.trace);
  if(!i)await capture('focus');
 }
 for(const j of c.pointers){
  const box=c.boxes[2*j],position={x:Math.round(box.x+box.w/2),y:40};
  const pointer=type=>send({type,position,button:'left'});
  pointer('pointer-moved');await capture('hover'+j);
  pointer('pointer-pressed');await capture('down'+j);
  pointer('pointer-released');await wait(50);
 }
 assert.equal(ui.trace.split('/')[1],String(c.events.length));
 assert.equal(ui.trace.split('/').at(-1),c.events.join(''));
}
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
