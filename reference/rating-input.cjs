const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-rating.slint');
const keys=['Tab','Home','End','LeftArrow','RightArrow','UpArrow','DownArrow','Space'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window { out property <string> trace:root.title;'+keys);
const ui=new (slint.loadSource(source,file,{style:'fluent'}).Ratings)();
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
  const file=path.resolve(__dirname,'../.local/rating',process.argv[3]+'-'+frame);
  fs.writeFileSync(file,title);
  for(let i=0;fs.existsSync(file);i++){assert(i<400);await wait(15)}
 }
 send({type:'pointer-moved',position:{x:6,y:6}});
 await capture('rest','Rating/0/0');
 send({type:'pointer-moved',position:{x:77,y:210}});
 await capture('hover','Rating/0/0');
 send({type:'pointer-moved',position:{x:6,y:6}});
 for(const [k,v] of [['Tab','0/0'],['RightArrow','1/4'],['RightArrow','2/4.5'],['RightArrow','3/5'],['DownArrow','4/0.5'],['LeftArrow','5/5'],['Space','5/5'],['Home','5/5'],['End','5/5'],['Tab','5/5'],['Space','6/1']]){
  await key(ui['k'+k]);assert.equal(ui.trace,'Rating/'+v);
  if(k==='LeftArrow')await capture('keyboard',ui.trace);
 }
 for(const [x,v] of [[77,'7/2.5'],[77,'7/2.5'],[93,'8/3'],[155,'9/5']]){
  await click(x,210);assert.equal(ui.trace,'Rating/'+v);
 }
}
ui.tone=process.argv[4];
ui.dark=process.argv[2]==='1';
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
