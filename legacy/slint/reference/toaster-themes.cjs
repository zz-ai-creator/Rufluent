const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toaster-themes');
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
 for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true]){
  const id=tests.length;
  await start({scheme,rtl,id});
  await p.evaluate(()=>{
    const names=["One","Two","Three","Four","Five","Six","Seven","Eight"];
    ["top-start","top","top-end","bottom-start","bottom","bottom-end","top-start","bottom-end"].forEach((pos,i)=>add(names[i],pos));
  });
  await visible(8);
  const measure=()=>p.evaluate(()=>Array.from(document.querySelectorAll(".fui-Toast,.fui-ToastTitle,.fui-ToastTitle__media,.fui-Link"),el=>{
    const {x,y,width,height}=el.getBoundingClientRect();
    return [el.classList[0],x,y,width,height,el.closest(".fui-Toast").querySelector(".fui-ToastTitle").innerText];
  }));
  const boxes=await measure();
  await p.screenshot({path:path.join(dir,id+".png")});
  await p.locator(".fui-Toast").filter({hasText:"Seven"}).getByText("Dismiss").click();
  await p.mouse.move(1,1);
  await visible(7);
  await p.screenshot({path:path.join(dir,id+"-closed.png")});
  const closed=await measure();
  assert.equal(boxes.length,32);assert.equal(closed.length,28);
  tests.push({id,scheme,rtl,boxes,closed});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
