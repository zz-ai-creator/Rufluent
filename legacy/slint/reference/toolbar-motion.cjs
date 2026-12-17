const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toolbar-stack');
fs.mkdirSync(dir,{recursive:true});
const automatic=process.argv.includes('--automatic');
const appearances=process.argv.includes('--appearance');
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,appearances?'toolbar-appearance.jsx':'toolbar-radio.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const reduce of [false,true]){
  const p=await browser.newPage({viewport:{width:480,height:240},reducedMotion:reduce?'reduce':'no-preference'});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  const variants=appearances?['subtle','primary','transparent']:[null];
  for(let scheme=0;scheme<9;scheme++)for(const appearance of variants)
  for(const kind of automatic?[1,2]:appearances?[0,1,2]:[0])for(const checked of kind?[false,true]:[false]){
   const cfg={scheme,appearance,kind,checked,automatic,size:'medium',id:tests.length};
   await p.evaluate(c=>show(c),cfg);
   const point=appearances?await p.locator('button').boundingBox():null;
   if(!appearances)await p.waitForTimeout(140);
   const steps=[];
   for(const op of ['hover','press','release','leave']){
    if(op==='hover')await p.mouse.move(point?point.x+12:68,point?point.y+12:115);
    if(op==='press')await p.mouse.down();
    if(op==='release')await p.mouse.up();
    if(op==='leave')await p.mouse.move(1,1);
    const state=await p.evaluate(({reduce,appearances})=>{
     const b=document.querySelectorAll('button')[appearances?0:3],icon=b.querySelector('svg');
     const animations=b.getAnimations({subtree:true});
     const props=animations.map(a=>[a.transitionProperty,a.effect.getTiming().duration,a.effect.getTiming().easing,a.effect.target.tagName]);
     for(const a of animations)a.pause();
     const samples=(reduce?[1,100]:Array.from({length:101},(_,i)=>i)).map(ms=>{
      for(const a of animations)a.currentTime=ms;
      const s=getComputedStyle(b);
      return {ms,fill:s.backgroundColor,ink:s.color,tint:getComputedStyle(icon).color};
     });
     for(const a of animations)a.finish();
     return {props,samples,selected:b.getAttribute('aria-checked')??b.getAttribute('aria-pressed')};
    },{reduce,appearances});
    steps.push({op,...state});
   }
   tests.push({...cfg,reduce,steps});
  }
  await p.close();
 }
 fs.writeFileSync(path.join(dir,automatic?'automatic-motion.json':appearances?'appearance-motion.json':'motion.json'),JSON.stringify(tests),'utf8');
 console.log(tests.length,'toolbar motion scenarios');
 }finally{await browser.close()}

})().catch(e=>{console.error(e);process.exitCode=1});
