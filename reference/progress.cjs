const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const scoped=process.argv.includes('--themes');
const dir=path.resolve(__dirname,scoped?'../.local/progress-themes':'../.local/progress');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'progress.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const reduced of [false,true]){
 const p=await browser.newPage({viewport:{width:960,height:560},reducedMotion:reduced?"reduce":"no-preference"});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const i of Array.from({length:scoped?9:2},(_,i)=>i))for(const rtl of [false,true]){
  const id=tests.length,scheme=scoped?i:-1,dark=!scoped&&i===1;
  await p.evaluate(o=>show(o),{scheme,dark,rtl,id});
  await p.locator(`[data-id="${id}"]`).waitFor({timeout:2500});
  await p.waitForFunction(()=>document.getAnimations().length===16,undefined,{timeout:2500});
  const info=await p.getByRole("progressbar").evaluateAll(els=>els.map(el=>{
   const bar=el.firstElementChild,c=getComputedStyle(bar);
   return [el.getAttribute('aria-valuenow'),el.getAttribute('aria-valuemax'),c.width,c.backgroundColor,c.transitionDuration]
  }));
  assert.equal(info.length,84);
  for(let i=0;i<4;i++){
    assert.equal(info[80+i][3],info[i*20][3]);
    const el=p.getByRole("progressbar").nth(80+i);
    assert.equal(await el.getAttribute("aria-valuenow"),"0.65");
    assert(await el.getAttribute("aria-describedby"));
    assert(await el.getAttribute("aria-labelledby"));
  }
  for(let i=0;i<80;i++){
   const j=i%20,[v,max,w,color,dur]=info[i];
   if(j<16){
    assert.equal(+v,[0,0,0.01,0.005,0.25,0.333,0.5,0.75,1,1,40,75,0.5,0.25,4,0.7][j]);
    assert.equal(+max,j===10||j===11?100:j===14?8:1);
    assert.equal(dur,+v>0.01?"0.3s":"0s");
   }else{
    assert.equal(v,null);assert.equal(max,null);
    assert.equal(w,reduced?"200px":"66px");assert.equal(color,info[0][3]);
   }
  }
  const fieldY=Math.round((await p.getByRole("progressbar").nth(80).boundingBox()).y);
  for(const phase of [0,0.125,0.25,0.375,0.5,0.625,0.75,0.875]){
   const n=tests.length;
   const motion=await p.evaluate(t=>{
    const animations=document.getAnimations();
    for(const a of animations){a.pause();a.currentTime=t*3000}
    const el=animations[0].effect.target,cs=getComputedStyle(el);
    return [el.getBoundingClientRect().x,cs.opacity,cs.translate,animations[0].effect.getTiming().duration]
   },phase);
   assert.equal(motion[3],3000);
   tests.push({id:n,scheme,fieldY,dark,rtl,reduced,phase,motion});
   await p.screenshot({path:path.join(dir,n+".png")});
  }
 }
 await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
