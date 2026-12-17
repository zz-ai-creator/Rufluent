const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-radio.slint');
const keys=['Tab','Home','End','LeftArrow','RightArrow','UpArrow','DownArrow','Space'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title;'+keys);
const ui=new (slint.loadSource(source,file,{style:'fluent'}).Radios)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
async function click(x,y){
 const position={x,y};
 for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
  send({type,position,button:'left'}); await wait(45);
 }
}
async function key(text){
 for(const type of ['key-pressed','key-released']){send({type,text});await wait(40)}
}
async function test(){
 await wait(550);send({type:'window-active-changed',active:true});
 const point={x:32,y:32};
 const pointer=type=>send({type,position:point,button:'left'});
 async function capture(frame,title){
  await wait(145);

  assert.equal(ui.trace,title);
  const file=path.resolve(__dirname,'../.local/radio',process.argv[3]+'-'+frame);
  fs.writeFileSync(file,title);
  for(let i=0;fs.existsSync(file);i++){assert(i<400);await wait(15)}
 }
 send({type:'pointer-moved',position:{x:6,y:6}});
 await capture('rest','Radio/0/');
 for(const [k,expected] of [['Tab','0/'],['RightArrow','1/0/0/night'],['DownArrow','2/0/0/auto'],['DownArrow','3/0/0/day'],['LeftArrow','4/0/0/auto'],['Home','4/0/0/auto'],['End','4/0/0/auto'],['Tab','4/0/0/auto'],['Space','5/0/2/day']]){
  await key(ui['k'+k]);assert.equal(ui.trace,'Radio/'+expected);
 }
 await capture('focus','Radio/5/0/2/day');
 for(const [x,y] of [[128,186],[128,186],[191,186],[359,186]]){
  await click(x,y);assert.equal(ui.trace,'Radio/6/1/0/night');
 }
 await click(189,370);
 for(const kind of ['unchecked','checked']){
  const title=kind==='unchecked'?'Radio/7/2/0/auto':'Radio/8/0/0/day';
  pointer('pointer-moved');await capture(kind+'-hover',title);
  pointer('pointer-pressed');await capture(kind+'-pressed',title);
  pointer('pointer-released');await wait(55);assert.equal(ui.trace,'Radio/8/0/0/day');
 }
}
ui.dark=process.argv[2]==='1';
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
