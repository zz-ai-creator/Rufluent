const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),[name,id]=process.argv.slice(2);
const dir=path.resolve(__dirname,'../.local',name);
const file=path.resolve(__dirname,'../gallery/only-'+name+'.slint');
const keys={Shift:"Shift",F10:"F10",ContextMenu:"Menu",Enter:'Return',Escape:'Escape',Tab:'Tab'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('title:','title: observed; out property <string> observed:').replace('inherits Window {','inherits Window {'+fields);
const info=name==='info',c=vmUtf8.json(path.join(dir,'tests.json'))[+id];
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true})[info?'InfoExample':'PopExample'];
const ui=new Probe();
for(const k of ['dark','rtl','size',...(info?['top','required','standalone','info']:['mode','appearance'])])ui[k]=c[k];
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
const token=process.argv[4];
async function test(){
 if(token)ui.show();
 const report=[];
 await wait(350);send({type:'window-active-changed',active:true});
 send({type:'pointer-moved',position:{x:2,y:2}});
 for(const [i,s] of c.steps.entries()){
  send({type:'window-active-changed',active:true});
  if(s.target){
   const [x,y]=s.target,position={x,y},button=s.key==='right'?'right':'left';
   if(['move','click','right'].includes(s.key))send({type:'pointer-moved',position});
   if(['down','click','right'].includes(s.key))send({type:'pointer-pressed',position,button});
   await wait(32);
   if(['up','click','right'].includes(s.key))send({type:'pointer-released',position,button});
  }else if(!['wait','base'].includes(s.key)){
   const chord=s.key.split('+').map(k=>k==='Space'?' ':ui['k'+k]);
   for(const text of chord)send({type:'key-pressed',text});
   for(const text of chord.reverse())send({type:'key-released',text});
  }
  await wait(s.wait??70);
  const expected='Info/'+Number(s.open)+(info?Number(s.focus):s.focus);
  report.push({id:+id,i,key:s.key,expected,actual:ui.observed});
  assert.equal(ui.observed,expected,name+'/'+id+'/'+i+' '+s.key+' '+ui.observed);
  if(token){
   const marker=path.join(dir,token+'-'+i);
   fs.writeFileSync(marker,expected);
   for(let j=0;fs.existsSync(marker);j++){assert(j<400);await wait(10)}
  }
 }
 fs.writeFileSync(path.join(dir,'input-'+id+'.json'),JSON.stringify(report,null,2));
}
slint.runEventLoop({quitOnLastWindowClosed:false});
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{if(token)ui.hide();slint.quitEventLoop()});
