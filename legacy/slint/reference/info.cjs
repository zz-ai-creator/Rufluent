const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/info');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'info.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const size of ["small","medium","large"])for(const rtl of [false,true])for(const standalone of [false,true]){
  const id=tests.length,dark=rtl,required=!standalone&&size==="medium",top=standalone?20:138;
  const info=standalone?"Name shown on the profile.":"This name is visible to everyone who can open this project.";
  const cfg={id,size,rtl,dark,required,top,info,standalone};
  const p=await browser.newPage({viewport:{width:560,height:250}});
  await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  const b=await p.locator(".fui-InfoButton").boundingBox(),target=[Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)];
  const steps=[];
  const record=async (key,point)=>{
    await p.waitForTimeout(390);
    const data=await p.evaluate(()=>{
      const btn=document.querySelector(".fui-InfoButton");
      const boxes=Array.from(document.querySelectorAll(".fui-InfoButton,.fui-Label,.fui-PopoverSurface"),el=>{
        const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]});
      return {open:!!document.querySelector(".fui-PopoverSurface"),focus:document.activeElement===btn,boxes};
    });
    await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});steps.push({...data,key,target:point});
  };
  await record("base");
  for(const key of ["Tab","Enter","Escape","Space","Tab"]){await p.keyboard.press(key);await record(key)}
  await p.mouse.move(...target);await record("move",target);
  await p.mouse.down();await record("down",target);
  await p.mouse.up();await record("up",target);
  await p.mouse.click(...target);await record("click",target);
  await p.mouse.click(...target);await record("click",target);
  await p.mouse.click(270,221);await record("click",[270,221]);
  await p.mouse.click(...target);await record("click",target);
  await p.mouse.click(50,185);await record("click",[50,185]);
  console.log(id,steps.map(s=>Number(s.open)+""+Number(s.focus)).join(" "),steps[2].boxes);
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
