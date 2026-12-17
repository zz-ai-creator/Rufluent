const path=require('node:path'),assert=require('node:assert/strict'),utf8=require('../tools/utf8.cjs'),fs=require('node:fs');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/carousel-themes');
const file=path.resolve(__dirname,'../gallery/only-carousel.slint');
const source=utf8.read(file).replace('inherits Window {','inherits Window {out property <string> status: root.title; out property <bool> playing: carousel.playing; in property <bool> can-drag; in property <int> delay; public function enter-card(){ card.focus(); } public function leave-card(){ outside.focus(); } card := FocusScope { focus-on-tab-navigation:false; } outside := FocusScope { focus-on-tab-navigation:false; }').replace('draggable: true;', 'draggable: root.can-drag; viewport-focus: card.has-focus;').replace('root.exercise ? 1200ms','root.exercise ? root.delay*1ms');
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).CarouselExample;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const {chromium}=require('playwright-core');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'carousel.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const interval=500;
const actions=[
 ['play',110],['enter',640],['focus',50],['leave',630],['blur',240],['wait',420],
 ['focus',620],['enter',30],['blur',630],['leave',200],['wait',460],['wait',130],['last',310],['wait',320],
 ['play',130],['enter',120],['leave',640]
];
async function capture(){
 const browser=await chromium.launch({channel:'chrome'});
 const cases=[];
 try{
 for(const rtl of [false,true])for(const draggable of [true,false]){
  const cfg={interval,draggable,probe:true,scheme:rtl?1:0,rtl,wide:true,brand:true,play:true,exercise:true,circular:draggable};
  const p=await browser.newPage({reducedMotion:'reduce',viewport:{width:400,height:220}});
  await p.setContent('<!doctype html><html dir="'+(rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  const play=p.locator('.fui-CarouselAutoplayButton');
  await play.waitFor();await p.waitForTimeout(150);
  const b=await play.boundingBox(),x=b.x+b.width/2,y=b.y+b.height/2;
  const last=await p.locator('.fui-CarouselNavButton').last().boundingBox();
  const lx=last.x+last.width/2,ly=last.y+last.height/2;
  const steps=[];
  for(const [op,ms] of actions){
   if(op==='last')await p.mouse.click(lx,ly);
   if(op==='play')await p.mouse.click(x,y);
   if(op==='enter')await p.mouse.move(180,60);
   if(op==='leave')await p.mouse.move(3,3);
   if(op==='focus')await p.evaluate(()=>{const el=document.querySelector('.fui-CarouselViewport');el.tabIndex=-1;el.focus()});
   if(op==='blur')await play.focus();
   await p.waitForTimeout(ms);
   steps.push({op,ms,...await p.evaluate(()=>({index:window.carousel.activeIndex,log:events.join('-'),playing:document.querySelector('.fui-CarouselAutoplayButton').getAttribute('aria-pressed')==='true'}))});
  }
  cases.push({cfg,x,y,lx,ly,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,'autoplay.json'),JSON.stringify(cases,null,2),'utf8');
 }finally{await browser.close()}
}
async function run(){
 if(!process.argv.includes('--replay'))await capture();
 const rows=[];
 for(const {cfg,x,y,lx,ly,steps} of utf8.json(path.join(dir,'autoplay.json'))){
  const {probe,interval,draggable,...props}=cfg;
  const ui=new Probe({...props,delay:interval,can_drag:draggable});
  const send=(type,x,y)=>ui.window.dispatchEvent({type,position:{x,y},button:'left'});
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  await wait(90);
  for(const [i,{op,ms,index,log,playing}] of steps.entries()){
   if(op==='play'||op==='last'){
    const [px,py]=op==='play'?[x,y]:[lx,ly];
    for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send(type,px,py);
   }
   if(op==='enter')send('pointer-moved',180,60);
   if(op==='leave')send('pointer-moved',3,3);
   if(op==='focus')ui.enter_card();
   if(op==='blur')ui.leave_card();
   await wait(ms);
   const [,,page,events]=ui.status.split('/');
   rows.push({rtl:cfg.rtl,draggable,i,op,expected:[index,log,playing],actual:[Number(page),events,ui.playing]});
  }
  ui.hide();
 }
 fs.writeFileSync(path.join(dir,'autoplay-result.json'),JSON.stringify(rows,null,2),'utf8');
 const errors=rows.filter(r=>JSON.stringify(r.expected)!==JSON.stringify(r.actual));
 console.log(rows.length,'steps',errors.length,'errors',errors.slice(0,3));
 assert.equal(rows.length,4*actions.length);assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
