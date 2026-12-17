const quick=process.argv.includes('--quick');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/drawer-motion');
fs.mkdirSync(dir,{recursive:true});
async function reference(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'drawer.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const results=[];
 try{
 const p=await browser.newPage({viewport:{width:540,height:440},reducedMotion:'no-preference'});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const overlay of [true,false])for(const size of ['small','medium','large','full'])for(const position of ['start','bottom','end'])for(const enter of [true,false]){
  if(quick&&results.length>=2)break;
  const rtl=position==='end',cfg={id:results.length,overlay,size,position,rtl,scheme:rtl?7:0};
  await p.evaluate(({cfg,enter})=>{
   document.documentElement.dir=cfg.rtl?'rtl':'ltr';
   window.opts=cfg;show({...opts,external:!enter});
  },{cfg,enter});
  await p.waitForTimeout(75);
  await p.evaluate(enter=>show({...opts,external:enter}),enter);
  await p.waitForTimeout(55);
  const data=await p.evaluate(({enter,position})=>{
   const panel=document.querySelector('.fui-OverlayDrawer,.fui-InlineDrawer');
   const tracks=()=>document.getAnimations().filter(a=>a.effect.target===panel||a.effect.target.className.includes('backdrop'));
   function state(){
    const el=document.querySelector('.fui-OverlayDrawer,.fui-InlineDrawer');
    const bg=tracks().find(a=>a.effect.target!==el)?.effect.target;
    const {x,y}=el.getBoundingClientRect();
    return [x,y,+getComputedStyle(el).opacity,bg?+getComputedStyle(bg).opacity:0];
   }
   const before=tracks();
   const duration=before[0].effect.getTiming().duration;
   const at=Math.round(duration*({start:.25,bottom:.5,end:.75})[position]);
   for(const a of before)a.currentTime=at;
   const initial=state();
   show({...opts,external:!enter});
   const after=tracks();
   const start=state();
   const info=after.map(a=>({same:before.includes(a),rate:a.playbackRate,duration:a.effect.getTiming().duration,time:a.currentTime}));
   const samples=[];
   for(const a of after)a.pause();
   for(const t of [0,10,Math.round(duration/4),duration/2,duration-1,duration]){
    for(const a of after)a.currentTime=t;
    samples.push({t,state:state()});
   }
   for(const a of after)a.finish();
   return {duration,at,initial,start,info,samples};
  },{enter,position});
  results.push({...cfg,enter,...data});
 }
 fs.writeFileSync(path.join(dir,quick?'reverse-probe.json':'reverse.json'),JSON.stringify(results,null,2),'utf8');
 }finally{await browser.close()}
}
reference().catch(e=>{console.error(e);process.exitCode=1});
