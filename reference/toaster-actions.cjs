const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toaster-actions');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toaster.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:1024,height:520}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const start=async opts=>{
  await p.evaluate(o=>show(o),opts);
  await p.waitForFunction(()=>window.ready);
  await p.waitForTimeout(60);
 };
 const visible=async n=>{
  await p.waitForFunction(k=>document.querySelectorAll('.fui-Toast').length===k,n,{timeout:3000});
  await p.waitForTimeout(380);
  await p.evaluate(async()=>Promise.allSettled(document.getAnimations().filter(a=>!a.effect.target.hasAttribute("data-timer-status") && a.effect.getTiming().iterations!==Infinity).map(a=>a.finished)));
 };
 for(const dark of [true,false])for(const rtl of [false,true])for(const [trigger,secondary] of [[true,true],[false,true],[true,false],[false,false]]){
  const id=tests.length,steps=[];
  await start({id,dark,rtl,shortcut:true});
  await p.evaluate(o=>{
   document.querySelector("#origin").focus();
   multi(o.trigger,o.secondary,o.timeout);
  },{trigger,secondary,timeout:id===0?1800:-1});
  await visible(1);
  const record=async key=>{
   if(key==="Hold")await p.waitForTimeout(2050);
   else await p.keyboard.press(key);
   await p.waitForTimeout(key==="Escape"?740:45);
   const step=await p.evaluate(()=>{
    const el=document.activeElement,card=el.closest(".fui-ToastContainer");
    const name=el.classList.contains("fui-Link")?el.innerText:card?"Card":el.id;
    const boxes=Array.from(document.querySelectorAll(".fui-Link"),l=>{
     const {x,y,width,height}=l.getBoundingClientRect();
     return [l.innerText,x,y,width,height];
    });
    return {name,actions:actions.join("-"),boxes};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...step,key});
  };
  for(const k of ["F6","Shift+Tab","Shift+Tab","Shift+Tab","Shift+Tab","Tab","Tab","Tab","Tab"])await record(k);
  for(let i=0;i<3&&steps.at(-1).name!=="Open";i++)await record("Tab");
  assert.equal(steps.at(-1).name,"Open");
  await record("Enter");
  if(id===0)await record("Hold");
  await record("Space");
  assert.equal(steps.at(-1).actions,"Open-Open");
  await record("Escape");
  assert.equal(steps.at(-1).name,"origin");
  console.log(id,steps.map(s=>s.name).join(" "));
  tests.push({id,trigger,secondary,rtl,dark,steps});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
