const path=require('node:path'),utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/color-themes');
const c=utf8.json(path.join(dir,'tests.json'))[Number(process.argv[2])];
const file=path.resolve(__dirname,'../gallery/only-color-area.slint');
process.env.SLINT_SCALE_FACTOR='1';
const keys={Tab:'Tab',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow',ArrowUp:'UpArrow',ArrowDown:'DownArrow',Home:'Home',End:'End'};
const source=utf8.read(file).replace('inherits Window {','inherits Window {out property <string> status: root.title;entry := FocusScope {focus-on-tab-navigation:false; focus-on-click:false;} public function reset-start(){entry.focus();}'+Object.entries(keys).map(([k,v])=>'out property <string> k'+k+': Key.'+v+';').join(' '));
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).ColorArea;
const {scheme,rtl,square}=c,ui=new Probe({scheme,rtl,square});
const send=e=>ui.window.dispatchEvent(e);
const key=(text,held=false)=>{
 send({type:'key-pressed',text});
 if(!held)send({type:'key-released',text});
};
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const lines=utf8.lines(process.stdin);
async function run(){
 ui.show();
 await wait(160);
 console.log('ready');
 let i=0;
 for(const [name,end] of Object.entries({base:0,final:6,tabbed:16,clicked:20,drag:24})){
  if((await lines.next()).value!==name)throw Error('Expected '+name);
  if(!end){
   send({type:'window-active-changed',active:true});
   send({type:'pointer-moved',position:{x:1,y:1}});
   ui.reset_start();
  }
  for(;i<end;i++){
   const {key:action,title}=c.steps[i];
   if(typeof action==='string')key(ui['k'+action]);
   else{
    const [x,y,t]=action;
    const pointer=type=>send({type,position:{x,y},button:'left'});
    pointer('pointer-moved');
    if(t===undefined||t===0.1)pointer('pointer-pressed');
    if(t===undefined||t===0.95)pointer('pointer-released');
   }

   if(Array.isArray(action))await wait(25);
   require('node:assert/strict').equal(ui.status,'ColorArea/'+title);
  }
  await wait(145);
  console.log(name);
 }
 await lines.next();
}
const pump=setInterval(()=>{},10);
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{clearInterval(pump);ui.hide();slint.quitEventLoop();process.stdin.unref()});
