const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toaster-motion');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toaster.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-threaded-animation']});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:360,height:240}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const start=async opts=>{
  await p.evaluate(o=>show(o),opts);
  await p.waitForFunction(()=>window.ready);
  await p.waitForTimeout(60);
 };
 for(const reduced of [false,true]){
  await p.emulateMedia({reducedMotion:reduced?"reduce":"no-preference"});
  await start({id:reduced?2:1});
  await p.evaluate(()=>add("Anchor","top"));
  await p.waitForTimeout(800);
  for(const closing of [false,true]){
   await p.evaluate(exit=>exit?api.dismissToast("One"):add("One","top"),closing);
   {
    await p.waitForFunction(()=>document.getAnimations().some(a=>a.playState==="running"),null,{timeout:2000});
    const timings=await p.evaluate(()=>{
     window.frameset=document.getAnimations().filter(a=>a.effect.target.querySelector(".fui-ToastTitle")?.innerText==="One");
     return frameset.map(a=>{a.pause();const {duration,delay,easing}=a.effect.getTiming();return [duration,delay,easing]});
    });
    console.log(closing,timings);
    assert.equal(timings.length,3);
    const size=reduced?1:200,fade=reduced?1:400;
    assert.deepEqual(timings.map(t=>t.slice(0,2)).sort(),closing?[[size,400],[size,400],[fade,0]].sort():[[size,0],[size,0],[fade,200]].sort());
   }
   for(const ms of reduced?(closing?[0,1,200,400,401]:[0,1,100,200,201]):[0,50,100,150,200,250,300,350,400,450,500,550,599]){
    await p.evaluate(t=>frameset.forEach(a=>a.currentTime=t),ms);
    await p.evaluate(async()=>{
     await Promise.all(frameset.map(a=>a.ready));
     await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
    });
    const boxes=await p.evaluate(()=>Array.from(document.querySelectorAll(".fui-ToastContainer"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();
     return [el.querySelector(".fui-ToastTitle").innerText,x,y,width,height,Number(getComputedStyle(el).opacity)];
    }));
    const id=tests.length;
    tests.push({id,reduced,closing,ms,boxes});
    await p.screenshot({path:path.join(dir,id+".png")});
   }
   await p.evaluate(()=>frameset.forEach(a=>a.finish()));
   await p.waitForTimeout(80);
  }
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
