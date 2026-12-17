const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-nav.slint');
const src=utf8.read(file).replace('RNav, NavKind','RNav, NavKind, RNavCategoryItem, RNavCategoryProvider, RNavSubItemGroup').replace('nav := RNav {','nav := RNav { reduced-motion:root.reduce;').replace('inherits Window {',`inherits Window {
 in property <bool> reduce;
 motion := RNavCategoryProvider { open:root.tools; reduced-motion:root.reduce; }
 group := RNavSubItemGroup { x:320px; small:root.small; links:nav.entries[4].children; reveal:motion.reveal; }
 arrow := RNavCategoryItem { x:320px; expanded:root.tools; reduced-motion:root.reduce; }
 out property <bool> mounted:motion.mounted;
 out property <float> alpha:group.opacity;
 out property <float> size:group.height/1px;
 out property <float> angle:arrow.chevron-angle/1deg;
 out property <float> total: nav.height/1px;
 out property <float> clock: animation-tick()/1ms;
 public function toggle() { nav.toggle(4); }
}`.slice(0,-1));
const {Navigation}=slint.loadSource(src,file,{style:'fluent',quiet:true});
const ui=new Navigation();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 await wait(200);
 const tests=utf8.json(path.resolve(__dirname,'../.local/nav-motion/tests.json'));
 assert.equal(tests.length,8);
 let base,count=0;
 for(const {small,rtl,open,frames,tracks} of tests){
  assert(tracks.some(([key,d])=>key==='icon'&&d===150));
  assert(tracks.some(([key,d])=>key==='group'&&d===200));
  ui.small=small;ui.rtl=rtl;
  if(open)base=ui.total;
  const height=small?56:80;
  const end=()=>assert.deepEqual([ui.total-base,ui.size,ui.alpha,ui.angle,ui.mounted],
    open?[height,height,1,180,true]:[0,0,0,0,false]);
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  ui.window.dispatchEvent({type:'pointer-moved',position:{x:1,y:1}});
  assert.deepEqual([ui.size,ui.alpha,ui.angle],open?[0,0,0]:[height,1,180]);
  const start=ui.clock;
  ui.toggle();
  let samples=0;
  const deadline=Date.now()+1500;
  do{
   assert(Date.now()<deadline,"animation clock stalled");
   const t=Math.round(ui.clock-start);
   const h=ui.total-base,a=ui.alpha,r=ui.angle;
   assert(Math.abs(h-ui.size)<0.01,JSON.stringify({open,t,h,base,size:ui.size,total:ui.total}));
   if(t>194)break;
   assert(ui.mounted);
   const candidates=frames.slice(Math.max(0,t-3),t+4);
   assert(candidates.some(([y,o,b])=>Math.abs(h-y)<0.5&&Math.abs(a-o)<0.007&&Math.abs(r-b)<1),
    JSON.stringify({open,t,h,a,r,expected:frames[t]}));
   if(a>0&&a<1)samples++;
   await wait(11);
   ui.window.dispatchEvent({type:"pointer-moved",position:{x:1,y:1}});
  }while(ui.clock-start<220);
  assert(samples>=5);
  count+=samples;
  await wait(60);
  end();
  ui.reduce=true;ui.toggle();assert.equal(ui.mounted,!open);ui.toggle();end();ui.reduce=false;
  await wait(250);
  end();
 }
 console.log('Nav motion passed',tests.length,'transitions',count,'intermediate samples');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{slint.quitEventLoop()});
