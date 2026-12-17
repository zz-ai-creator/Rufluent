const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-'+process.argv[4]+'.slint');
const keys=['Return','Tab','Home','End','LeftArrow','RightArrow','UpArrow','DownArrow','Space'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title; out property <int> focus-row:-1;'+keys).replace('changed current =>', 'changed has-focus => { if self.has-focus { root.focus-row=idx; } else if root.focus-row==idx { root.focus-row=-1; } } changed current =>');
const ui=new (slint.loadSource(source,file,{style:'fluent'}).Tabs)();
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
async function test(){
 await wait(550);send({type:'window-active-changed',active:true});
 async function capture(frame){
  await wait(frame==='base'?150:620);
  if(frame==='final'){
   if(ui.focus_row<0){send({type:'window-active-changed',active:true});await wait(80)}
   assert.equal(ui.focus_row,1,'focus row before capture');
  }
  const file=path.resolve(__dirname,'../.local/tabs',process.argv[3]+'-'+frame);
  fs.writeFileSync(file,ui.trace);
  for(let i=0;fs.existsSync(file);i++){assert(i<400);await wait(15)}
  if(frame==='final')assert.equal(ui.focus_row,1,'focus row after capture');
 }
 send({type:'pointer-moved',position:{x:2,y:2}});
 assert.equal(ui.trace,'Tabs/Home//Home');
 await capture('base');
 for(const step of c.steps){
  await key(ui['k'+step.key.replace(/^Arrow(.+)$/,'$1Arrow').replace('Enter','Return')]);
  await wait(15);
  assert.equal(ui.trace,['Tabs',step.focus,step.events.join(''),step.checked[0]].join('/'),step.key);
 }
 await capture('final');
 for(const step of c.clicks){
  const [,x,y,w,h]=c.boxes[step.index];await click(Math.round(x+w/2),Math.round(y+h/2));
  assert.deepEqual(ui.trace.split('/').slice(2),[step.events.join(''),step.checked[0]]);
 }
 send({type:'pointer-moved',position:{x:1,y:1}});
 await capture('clicked');
}
const c=vmUtf8.json(require('node:path').resolve(__dirname,'../.local/tabs/tests.json'))[+process.argv[2]];
ui.dark=c.dark;ui.vertical=c.vertical;ui.rtl=c.rtl;ui.scale=['small','medium','large'].indexOf(c.size);ui.auto_select=c.auto;
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
