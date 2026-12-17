const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toaster');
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
 for(const dark of [false,true])for(const rtl of [false,true]){
  const id=tests.length;
  await start({dark,rtl,id});
  await p.evaluate(()=>{
    const names=["One","Two","Three","Four","Five","Six","Seven","Eight"];
    ["top-start","top","top-end","bottom-start","bottom","bottom-end","top-start","bottom-end"].forEach((pos,i)=>add(names[i],pos));
  });
  await visible(8);
  const boxes=await p.evaluate(()=>Array.from(document.querySelectorAll(".fui-Toast,.fui-ToastTitle,.fui-ToastTitle__media,.fui-Link"),el=>{
    const {x,y,width,height}=el.getBoundingClientRect();
    return [el.classList[0],x,y,width,height,el.closest(".fui-Toast").querySelector(".fui-ToastTitle").innerText];
  }));
  await p.screenshot({path:path.join(dir,id+".png")});
  await p.locator(".fui-Toast").filter({hasText:"Seven"}).getByText("Dismiss").click();
  await p.mouse.move(1,1);
  await visible(7);
  await p.screenshot({path:path.join(dir,id+"-closed.png")});
  await p.locator(".fui-Link").first().press("Delete");
  await visible(6);
  await p.locator(".fui-Link").first().press("Escape");
  await visible(0);
  tests.push({id,dark,rtl,boxes});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 await start({id:10,limit:1});
 await p.evaluate(()=>{add("A","bottom");add("B","bottom",5);add("C","bottom",1);add("D","bottom",1)});
 const order=[];
 for(let i=0;i<4;i++){
  await visible(1);
  order.push(await p.locator(".fui-ToastTitle").innerText());
  await p.locator(".fui-Link").click();
  await p.mouse.move(1,1);
  await p.waitForTimeout(370);
 }
 assert.deepEqual(order,["A","C","D","B"]);
 await visible(0);
 await p.evaluate(()=>add("Clock","bottom",0,900));
 await p.locator(".fui-ToastTitle").waitFor({timeout:2000});
 await p.evaluate(()=>api.pauseToast("Clock"));
 await p.waitForTimeout(1100);
 assert.equal(await p.locator(".fui-Toast").count(),1);
 await p.evaluate(()=>api.playToast("Clock"));
 await visible(0);
 await p.evaluate(()=>add("Hover","bottom",0,900));
 await p.locator(".fui-ToastTitle").hover({timeout:2500});
 await p.waitForTimeout(1100);
 assert.equal(await p.locator(".fui-Toast").count(),1);
 await p.mouse.move(1,1);
 await visible(0);
 fs.writeFileSync(path.join(dir,"behavior.json"),JSON.stringify({order,events:await p.evaluate(()=>window.events)}));
 }finally{await browser.close()}
})();
