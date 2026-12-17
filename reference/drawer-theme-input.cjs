const path=require('node:path'),utf8=require('../tools/utf8.cjs'),fs=require('node:fs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/drawer-themes');
function probe(nav){
 const file=path.resolve(__dirname,nav?'../gallery/only-nav-drawer.slint':'../gallery/only-drawer.slint');
 const src=utf8.read(file).replace('inherits Window {','inherits Window {out property <string> log: root.events;')
  .replace('drawer := RNavDrawer {','drawer := RNavDrawer { reduced-motion: true;');
 return slint.loadSource(src,file,{style:'fluent',quiet:true})[nav?'DrawerDemo':'Demo'];
}
const Nav=probe(true),Drawer=probe(false),wait=ms=>new Promise(r=>setTimeout(r,ms));
async function run(){
 const rows=[];
 for(const c of utf8.json(path.join(dir,'tests.json'))){
  const {scheme,rtl,small,overlay}=c,opts={scheme,rtl,at_end:c.end};
  const ui=c.nav?new Nav({...opts,small}):new Drawer({...opts,overlay,reduced:true,bottom:c.position==='bottom'});
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});
  send({type:'pointer-moved',position:{x:1,y:1}});
  await wait(60);
  for(const {label,x,y,log} of c.steps){
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x,y},button:'left'});
   await wait(30);
   rows.push({id:c.id,label,x,y,log,actual:ui.log});
  }
  ui.hide();
 }
 fs.writeFileSync(path.join(dir,'input.json'),JSON.stringify(rows,null,2),'utf8');
 const errors=rows.filter(r=>r.log!==r.actual);
 console.log(rows.length,'steps',errors.length,'errors',errors.slice(0,3));
 assert.equal(rows.length,504);assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
