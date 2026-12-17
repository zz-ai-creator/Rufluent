const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/drawer-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'drawer.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const overlay of [false,true])for(const position of ['start','end','bottom'])for(const dark of [false,true]){
  const c={overlay,position,dark,rtl:dark},steps=[];
  const p=await browser.newPage({viewport:{width:540,height:440},reducedMotion:'reduce'});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),{...c,extent:64});
  const body=p.locator('.fui-DrawerBody');await body.waitFor();
  await p.waitForTimeout(350);
  const viewport=await body.evaluate(el=>el.clientHeight);
  for(const [delta,offset] of [[-30,0],[1,0],[2,0],[2,1],[140,0],[140,1],[140,74],[140,137],[140,138],[140,139],[140,200],[40,null],[0,null]]){
   const extent=viewport+delta;
   await p.evaluate(o=>show(o),{...c,extent});
   if(offset!==null)await body.evaluate((el,v)=>el.scrollTop=v,offset);
   await p.waitForTimeout(65);
   await p.evaluate(()=>document.getAnimations().forEach(a=>a.finish()));
   const data=await body.evaluate(el=>{
    function line(sel,pseudo){
     const s=getComputedStyle(document.querySelector(sel),pseudo);
     return [s.content!=='none'&&s.opacity==='1',s.height,s.backgroundColor,s.transitionDuration,s.transitionTimingFunction];
    }
    return {state:window.placement,top:el.scrollTop,height:el.clientHeight,header:line('.fui-DrawerHeader','::after'),footer:line('.fui-DrawerFooter','::before')};
   });
   steps.push({extent,offset,...data});
  }
  tests.push({...c,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})();
