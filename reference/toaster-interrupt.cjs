const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toaster-interrupt');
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
 for(const cut of [100,300,450]){
  const reduced=false;
  const capture=async(ms,closing)=>{
    const boxes=await p.evaluate(()=>Array.from(document.querySelectorAll(".fui-ToastContainer"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();
     return [el.querySelector(".fui-ToastTitle").innerText,x,y,width,height,Number(getComputedStyle(el).opacity)];
    }));
    const id=tests.length;
    assert.equal(boxes.length,2);
    if(!closing)assert(boxes.find(b=>b[0]==='One')[5]<1);
    if(ms===0)assert.deepEqual(boxes.find(b=>b[0]==='One').slice(4),[46,1]);
    tests.push({id,cut,reduced,closing,ms,boxes});
    await p.screenshot({path:path.join(dir,id+".png")});
  };
  await start({id:cut});
  await p.evaluate(()=>add("Anchor","top"));
  await p.waitForTimeout(800);
  await p.evaluate(()=>add("One","top"));
  await p.waitForFunction(()=>document.getAnimations().some(a=>a.playState==='running'));
  await p.evaluate(async cut=>{
   window.enter=document.getAnimations().filter(a=>a.effect.target.querySelector('.fui-ToastTitle')?.innerText==='One');
   if(enter.length!==3)throw Error('Missing entry animation');
   for(const a of enter){a.pause();a.currentTime=cut}
   await Promise.all(enter.map(a=>a.ready));
   await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
  },cut);
  await capture(cut,false);
  await p.evaluate(()=>api.dismissToast('One'));
  await p.waitForFunction(()=>document.getAnimations().some(a=>!enter.includes(a)&&a.effect.target.querySelector('.fui-ToastTitle')?.innerText==='One'),null,{timeout:2500});
    const timings=await p.evaluate(()=>{
     window.frameset=document.getAnimations().filter(a=>a.effect.target.querySelector(".fui-ToastTitle")?.innerText==="One");
     return frameset.map(a=>{a.pause();const {duration,delay,easing}=a.effect.getTiming();return [duration,delay,easing]});
    });
    assert.deepEqual(timings.map(t=>t.slice(0,2)).sort(),[[200,400],[200,400],[400,0]].sort());
    assert.equal(timings.length,3);
   for(const ms of [0,100,200,300,400,450,500,550,599]){
    await p.evaluate(t=>frameset.forEach(a=>a.currentTime=t),ms);
    await p.evaluate(async()=>{
     await Promise.all(frameset.map(a=>a.ready));
     await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
    });
    await capture(ms,true);
   }
   await p.evaluate(()=>frameset.forEach(a=>a.finish()));
   await p.waitForTimeout(80);
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
