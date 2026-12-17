const frames=process.argv.includes('--frames');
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
 for(const overlay of [true,false])for(const size of ['small','medium','large','full'])for(const position of ['start','end','bottom'])for(const rtl of [false,true]){
  if(quick&&results.length>0)break;
  if(frames&&size!=='small')continue;
  const cfg={id:results.length,overlay,size,position,rtl,scheme:rtl?7:0};
  await p.evaluate(c=>{document.documentElement.dir=c.rtl?'rtl':'ltr';show(c)},cfg);
  await p.waitForSelector('.fui-DrawerHeader');
  await p.waitForTimeout(65);
  for(const enter of [false,true]){
   await p.evaluate(enter=>Array.from(document.querySelectorAll('button')).find(b=>enter?b.textContent==='Open':b.ariaLabel==='Close').click(),enter);
   await p.waitForTimeout(48);
   if(frames){
    const framesAt=[];
    for(const ms of [50,125,200]){
     const bounds=await p.evaluate(t=>{
      const el=document.querySelector('.fui-InlineDrawer,.fui-OverlayDrawer');
      const animations=document.getAnimations().filter(a=>a.effect.target===el||a.effect.target.className.includes('backdrop'));
      if(!animations.length)throw Error('Missing animation');
      for(const a of animations){a.pause();a.currentTime=t}
      const {x,y,width,height}=el.getBoundingClientRect();
      return [x,y,width,height];
     },ms);
     const n=results.length*3+framesAt.length;
     await p.screenshot({path:path.join(dir,'react-'+n+'.png')});
     framesAt.push({n,ms,bounds});
    }
    await p.evaluate(()=>{for(const a of document.getAnimations())a.finish()});
    results.push({...cfg,enter,framesAt});
    await p.waitForTimeout(60);
    continue;
   }
   const data=await p.evaluate(()=>{
    const el=document.querySelector('.fui-InlineDrawer,.fui-OverlayDrawer');
    const animations=document.getAnimations().filter(a=>a.effect.target===el||a.effect.target.className.includes('backdrop'));
    const tracks=animations.map(a=>{a.pause();const {duration,easing}=a.effect.getTiming();return {target:a.effect.target===el?'panel':'backdrop',duration,easing}});
    const samples=[];
    const duration=tracks.find(t=>t.target==='panel')?.duration;
    if(!duration)throw Error('No panel animation '+JSON.stringify(document.getAnimations().map(a=>a.effect.target.className)));
    for(const t of [0,1,10,25,50,Math.floor(duration/2),duration-50,duration-10,duration-1,duration]){
     for(const a of animations)a.currentTime=t;
     const css=getComputedStyle(el),r=el.getBoundingClientRect(),bg=animations.find(a=>a.effect.target!==el)?.effect.target;
     samples.push({t,x:r.x,y:r.y,width:r.width,height:r.height,opacity:+css.opacity,backdrop:bg?+getComputedStyle(bg).opacity:null,shadow:css.boxShadow});
    }
    for(const a of animations)a.finish();
    return {tracks,samples};
   });
   results.push({...cfg,enter,...data});
   await p.waitForTimeout(50);
  }
 }
 fs.writeFileSync(path.join(dir,frames?'frames.json':quick?'probe.json':'tests.json'),JSON.stringify(results,null,2),'utf8');
 }finally{await browser.close()}
}
reference().catch(e=>{console.error(e);process.exitCode=1});
