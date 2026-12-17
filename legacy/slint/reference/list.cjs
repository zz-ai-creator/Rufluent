const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/list');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'list.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const composite of [false,true])for(const mode of ["none","single","multiselect"])for(const dark of [false,true]){
  const id=tests.length,rtl=dark,cfg={id,rtl,dark,mode,composite};
  const p=await browser.newPage({viewport:{width:300,height:220}});
  await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector(".fui-List");
  const steps=[];
  const run=async (key,target)=>{
   if(key==="click")await p.mouse.click(...target);
   else if(key==="move")await p.mouse.move(...target);
   else if(key==="down")await p.mouse.down();
   else if(key==="up")await p.mouse.up();
   else if(key!=="base")await p.keyboard.press(key);
   await p.waitForTimeout(65);
   const data=await p.evaluate(()=>{
    const box=document.querySelector(".fui-List"),options=Array.from(document.querySelectorAll(".fui-ListItem"));
    const boxes=Array.from(document.querySelectorAll(".fui-List,.fui-ListItem,.fui-Checkbox__indicator"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]});
    const active=options.indexOf(document.activeElement.closest(".fui-ListItem"));
    const state=options.map(el=>Number(el.getAttribute("aria-checked")==="true"||el.getAttribute("aria-selected")==="true")).join("");
    return {boxes,active,state,el:document.activeElement.className,outline:getComputedStyle(document.activeElement).outline,focus:document.activeElement.tagName==="INPUT",events:window.events.join("-")};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,target});
  };
  await run("base");
  for(const k of ["Tab","Space","ArrowDown","Enter","Space","ArrowDown","Enter","ArrowDown","Enter","Space","End","Space","Space","ArrowDown","Tab","Shift+Tab","Home"])await run(k);
  const point=(i,check=false)=>{const b=steps[0].boxes.filter(b=>b[0]==="fui-ListItem")[i];return [check?(rtl?264:36):120,b[2]+b[4]/2]};
  for(const i of [3,1,2])await run("click",point(i));
  if(mode!=="none"){await run("click",point(4,true));await run("click",point(0,true))}
  await run("move",[2,2]);await run("ArrowUp");
  if(mode!=="none"){
    await run("click",point(2,true));await run("move",[2,2]);await run("ArrowUp");await run("ArrowDown");
    await run("click",point(2,true));await run("move",[2,2]);await run("ArrowDown");await run("Space");
  }
  console.log(id,steps.map(s=>s.active+(s.focus?"c":"")).join(","),steps.at(-1).events);
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
