const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const grayscale=process.argv.includes('--grayscale');
const dir=path.resolve(__dirname,'../.local/popover',grayscale?'grayscale':'.');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'popover.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:grayscale?['--disable-lcd-text']:[]});
 try{
 const tests=[];
 for(const mode of ["click","hover","context"])for(const dark of [false,true]){
  const rtl=dark,id=tests.length,appearance=["normal","inverted","brand"][Math.floor(id/2)],size=["small","medium","large"][Math.floor(id/2)];
  const cfg={id,dark,rtl,mode,appearance,size};
  const p=await browser.newPage({viewport:{width:520,height:300}});
  await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector("button");
  const steps=[];
  const run=async (key,target,wait=400)=>{
   if(key==="click"||key==="right")await p.mouse.click(...target,{button:key==="right"?"right":"left"});
   else if(key==="move")await p.mouse.move(...target);
   else if(key!=="base"&&key!=="wait")await p.keyboard.press(key);
   await p.waitForTimeout(wait);
   const data=await p.evaluate(()=>{
    const boxes=Array.from(document.querySelectorAll(".fui-Button,.fui-PopoverSurface"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]});
    return {open:!!document.querySelector(".fui-PopoverSurface"),focus:document.activeElement.tagName==="BUTTON"?document.activeElement.innerText:"none",boxes};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,target,wait});
  };
  const anchor=[254,46],outside=[40,215];
  await run("base");
  if(mode==="click"){
    for(const key of ["Tab","Enter","Escape","Space","Tab"])await run(key);
    await run("click",outside);await run("click",anchor);await run("click",[250,110]);await run("click",outside);
  }else if(mode==="hover"){
    await run("move",anchor);await run("move",[260,112]);await run("move",outside,150);await run("wait",null,800);
    await run("move",anchor);await run("Escape");
  }else{
    for(const key of ["Tab","Shift+F10","Escape","ContextMenu","Escape"])await run(key);
    await run("move",outside);
    await run("click",anchor);await run("right",anchor);await run("Escape");await run("right",[288,55]);await run("click",outside);
  }
  console.log(id,steps.map(s=>s.key+"="+Number(s.open)+s.focus).join(" "),steps.find(s=>s.open)?.boxes);
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
