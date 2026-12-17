const path=require('node:path'),assert=require('node:assert/strict'),utf8=require('../tools/utf8.cjs'),fs=require('node:fs');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/toolbar-themes');
const file=path.resolve(__dirname,'../gallery/only-toolbar.slint');
const keys={Tab:'Tab',ArrowDown:'DownArrow',ArrowUp:'UpArrow',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow',End:'End',Home:'Home',Enter:'Return',Shift:'Shift'};
const source=utf8.read(file).replace('bar.index < 0','!bar.focused || bar.index < 0').replace('inherits Window {','inherits Window {out property <string> status: root.title;'+Object.entries(keys).map(([k,v])=>'out property <string> k'+k+': Key.'+v+';').join('\n'));
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).ToolbarGallery;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const rows=[];
 for(const c of utf8.json(path.join(dir,'tests.json'))){
  const {scheme,rtl,vertical,scale}=c;
  const ui=new Probe({scheme,rtl,vertical,scale});
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});
  send({type:'pointer-moved',position:{x:1,y:1}});
  await wait(50);
  for(const [i,{op,focus,log,checked}] of c.steps.entries()){
   if(typeof op==='number'){
    const [,x,y,w,h]=c.boxes[op];
    for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x:x+w/2,y:y+h/2},button:'left'});
   }else{
    const text=op==='Space'?' ':ui['k'+op];
    send({type:'key-pressed',text});send({type:'key-released',text});
   }
   await wait(12);
   rows.push({id:c.id,i,op,expected:['Toolbar',focus,log,checked].join('/'),actual:ui.status});
  }
  ui.hide();
 }
 fs.writeFileSync(path.join(dir,'input.json'),JSON.stringify(rows,null,2),'utf8');
 const errors=rows.filter(r=>r.expected!==r.actual);
 console.log(rows.length,'steps',errors.length,'errors',errors.slice(0,3));
 assert.equal(rows.length,2376);assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
