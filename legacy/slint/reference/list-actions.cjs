const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dpi=Number(process.argv[2]??100);
assert([100,125,150].includes(dpi));
const dir=path.resolve(__dirname,'../.local/list-actions'+(dpi===100?'':'-'+dpi));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'list-actions.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const composite of [true])for(const mode of ["none","single","multiselect"])for(const dark of [false,true]){
  const id=tests.length,rtl=dark,cfg={id,rtl,dark,mode,composite};
  const p=await browser.newPage({deviceScaleFactor:dpi/100,viewport:{width:300,height:220}});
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
   await p.waitForTimeout(150);
   const data=await p.evaluate(()=>{
    const box=document.querySelector(".fui-List"),options=Array.from(document.querySelectorAll(".fui-ListItem"));
    const boxes=Array.from(document.querySelectorAll(".fui-List,.fui-ListItem,.fui-Checkbox__indicator,.fui-ListItem .fui-Button"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]});
    const active=options.indexOf(document.activeElement.closest(".fui-ListItem"));
    const state=options.map(el=>Number(el.getAttribute("aria-checked")==="true"||el.getAttribute("aria-selected")==="true")).join("");
    const sub=active<0?-1:Array.from(options[active].querySelectorAll(".fui-Button")).indexOf(document.activeElement);
    return {boxes,active,state,sub,el:document.activeElement.className,outline:getComputedStyle(document.activeElement).outline,focus:document.activeElement.tagName==="INPUT",events:window.events.join("-")};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,target});
  };
  await run("base");
  const next=rtl?"ArrowLeft":"ArrowRight",prev=rtl?"ArrowRight":"ArrowLeft";
  for(const key of ["Tab","ArrowRight","Enter",next,"Space",next,prev,"Escape","ArrowDown","ArrowRight",next,"Enter","ArrowDown","ArrowRight","End","Home","ArrowUp","ArrowRight","Escape","Space","ArrowDown","ArrowRight","Tab","Shift+Tab"])await run(key);
  const controls=steps[0].boxes.filter(b=>b[0]==="fui-Button");
  for(const idx of [0,5,8]){
    const [,x,y,w,h]=controls[idx];
    await run("click",[x+w/2,y+h/2]);await run("move",[2,2]);await run("Escape");
  }
  console.log(id,steps.map(s=>s.active+"."+s.sub).join(","),steps.at(-1).events);
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
