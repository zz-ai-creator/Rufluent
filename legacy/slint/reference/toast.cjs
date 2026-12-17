const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const themed=process.argv.includes('--themes');
const grayscale=process.argv.includes('--grayscale');
const dir=path.resolve(__dirname,'../.local/toast'+(themed?'-themes':''),grayscale?'grayscale':'.');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toast.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:grayscale?['--disable-lcd-text']:[]});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:648,height:474}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const scheme of Array.from({length:themed?9:2},(_,i)=>i))for(const rtl of [false,true])for(const inverted of [false,true]){
  const id=tests.length,dark=scheme===1;
  await p.evaluate(o=>show(o),{dark,rtl,inverted,id,scheme:themed?scheme:-1});
  await p.waitForFunction(()=>document.querySelectorAll(".fui-Toast").length===6);
  await p.evaluate(()=>document.fonts.ready);
  const boxes=await p.evaluate(()=>Array.from(document.querySelectorAll(".fui-Toast,.fui-ToastTitle,.fui-ToastBody,.fui-ToastBody__subtitle,.fui-ToastTitle__media,.fui-Link"),el=>{
    const {x,y,width,height}=el.getBoundingClientRect();
    return [el.classList[0],x,y,width,height,getComputedStyle(el).fontWeight];
  }));
  assert.equal(boxes.filter(b=>b[0]==="fui-ToastTitle__media").length,4);
  await p.screenshot({path:path.join(dir,id+".png")});
  await p.getByText("Open",{exact:true}).first().click();
  assert.equal(await p.locator(".fui-Toast").count(),6);
  await p.getByText("Undo",{exact:true}).first().press("Enter");
  await p.getByText("Dismiss",{exact:true}).first().click();
  assert.deepEqual(await p.evaluate(()=>window.events),["Open","Undo","close","Dismiss","close"]);
  assert.equal(await p.locator(".fui-Toast").count(),4);
  await p.mouse.move(1,1);
  await p.screenshot({path:path.join(dir,id+"-closed.png")});
  tests.push({id,scheme,dark,rtl,inverted,boxes});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
