const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toaster-focus');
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
 for(const top of [false,true])for(const dark of [false,true]){
  const id=tests.length,steps=[];
  await start({id,dark,shortcut:true});
  await p.evaluate(t=>{
   document.querySelector("#origin").focus();
   add("Elsewhere",t?"bottom-end":"top-end");
   for(const name of ["First","Second","Third"])add(name,t?"top":"bottom");
  },top);
  await visible(4);
  for(const key of ["F6","ArrowDown","ArrowUp","Tab","Tab","ArrowUp","ArrowDown","Delete","Tab","Enter","Delete","Escape"]){
   await p.keyboard.press(key);
   if(["Delete","Enter","Escape"].includes(key))await p.waitForTimeout(820);
   await p.waitForTimeout(45);
   const step=await p.evaluate(()=>{
    const el=document.activeElement,card=el.closest(".fui-ToastContainer");
    const title=card?.querySelector(".fui-ToastTitle").innerText??el.id;
    const box=card?.getBoundingClientRect();
    return {title,link:el.classList.contains("fui-Link"),box:box&&[box.x,box.y,box.width,box.height]};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...step,key});
  }
  console.log(id,steps.map(s=>s.title+(s.link?"+":"")).join(","));
  assert.equal(steps[3].link,true);
  assert.deepEqual(steps[3].box,steps[4].box);
  assert.equal(steps[4].link,true);
  assert.equal(steps.at(-1).title,"origin");
  tests.push({id,top,dark,steps});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
