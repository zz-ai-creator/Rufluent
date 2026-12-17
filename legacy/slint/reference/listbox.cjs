const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/listbox');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'listbox.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const grouped of [false,true])for(const multi of [false,true])for(const dark of [false,true]){
  const id=tests.length,rtl=dark,cfg={id,rtl,dark,multi,grouped};
  const p=await browser.newPage({viewport:{width:300,height:340}});
  await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector(".fui-Listbox");
  const steps=[];
  const run=async (key,target)=>{
   if(key==="click")await p.mouse.click(...target);
   else if(key==="move")await p.mouse.move(...target);
   else if(key==="down")await p.mouse.down();
   else if(key==="up")await p.mouse.up();
   else if(key!=="base")await p.keyboard.press(key);
   await p.waitForTimeout(65);
   const data=await p.evaluate(()=>{
    const box=document.querySelector(".fui-Listbox"),options=Array.from(document.querySelectorAll(".fui-Option"));
    const boxes=Array.from(document.querySelectorAll(".fui-Listbox,.fui-Option,.fui-OptionGroup__label,.fui-Option__checkIcon"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]});
    const active=options.findIndex(el=>el.id===box.getAttribute("aria-activedescendant"));
    const state=options.map(el=>Number(el.getAttribute("aria-checked")==="true"||el.getAttribute("aria-selected")==="true")).join("");
    return {boxes,active,state,focus:document.activeElement===box,events:window.events.join("-")};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,target});
  };
  await run("base");
  for(const k of ["Tab","Home","ArrowDown","Space","ArrowDown","Enter","PageDown","ArrowDown","Space","PageUp","ArrowUp","End","Tab","Shift+Tab"])await run(k);
  const point=i=>{const b=steps[0].boxes.filter(b=>b[0]==="fui-Option")[i];return [100,b[2]+16]};
  await run("move",point(3));await run("down",point(3));await run("up",point(3));await run("click",point(1));await run("click",point(0));await run("move",[5,5]);await run("ArrowDown");
  console.log(id,steps.map(s=>s.active+"."+Number(s.focus)).join(" "),steps.at(-1).events);
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
