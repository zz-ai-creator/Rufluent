const group=Number(process.argv[2]??0);
if(!Number.isInteger(group)||group<0||group>4)throw Error('Invalid group');
const schemes=[2*group,2*group+1].filter(i=>i<9);
const vmUtf8=require('../tools/utf8.cjs');
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/skeleton'+(group?'-'+group:''));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'skeleton.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:"chrome"});
 try{
 const tests=[];
 for(const reduced of [false,true]){
 const p=await browser.newPage({viewport:{width:1232,height:720},reducedMotion:reduced?"reduce":"no-preference"});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const scheme of schemes)for(const rtl of [false,true])for(const pulse of [false,true])for(const translucent of [false,true]){
  const id=tests.length;
  await p.evaluate(o=>show(o),{scheme,rtl,pulse,translucent,id});
  await p.locator(`[data-id="${id}"]`).waitFor({timeout:2500});
  assert.equal(await p.getByRole("progressbar",{name:"Loading"}).and(p.locator('[aria-busy="true"]')).count(),20);
  const rects=await p.locator(".fui-SkeletonItem").evaluateAll(els=>els.map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect();
    return [x,y,width,height];
  }));
  assert.equal(rects.length,60);
  if(id===0)fs.writeFileSync(path.join(dir,"regions.json"),JSON.stringify(rects));
  else assert.deepEqual(rects,JSON.parse(vmUtf8.read(path.join(dir,"regions.json"))));
  for(const phase of (reduced?[0]:[0,0.125,0.25,0.375,0.5,0.625,0.75,0.875])){
   const n=tests.length;
   const css=await p.evaluate(({phase,reduced})=>{
    const animations=document.getAnimations();
    // Sample a full repeating cycle after the initial layer promotion.
    if(!reduced)for(const a of animations){a.pause();a.currentTime=(1+phase)*a.effect.getTiming().duration}
    else for(const a of animations)a.finish();
    const el=document.querySelector(".fui-SkeletonItem"),c=getComputedStyle(el,"::after");
    return [c.animationDuration,c.animationIterationCount,c.opacity,c.transform,getComputedStyle(el).backgroundColor,c.backgroundColor,c.backgroundImage];
   },{phase,reduced});
   assert.equal(css[0],reduced?"1e-05s":pulse?"1s":"3s");
   assert.equal(css[1],reduced?"1":"infinite");
   tests.push({id:n,scheme,rtl,reduced,pulse,translucent,phase,css});
   await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
   await p.screenshot({path:path.join(dir,n+".png")});
  }
 }
 await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
