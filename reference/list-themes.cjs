const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const wrapped=process.argv.includes("--wrap");
const labels=wrapped?["Review the workspace settings before publishing this update", "检查项目设置和资源目录，确认更新后再发布", "ワークスペースの設定を確認してから公開します", "작업 공간 설정을 확인한 후 변경 사항을 게시하세요", "Publish"]:undefined;
const dir=path.resolve(__dirname,wrapped?'../.local/list-wrap':'../.local/list-themes');
fs.mkdirSync(dir,{recursive:true});
const bundle=name=>require('esbuild').buildSync({entryPoints:[path.join(__dirname,name+'.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const actions of [false,true]){
 const code=bundle(actions?'list-actions':'list');
 for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true])for(const mode of ['none','single','multiselect']){
  const id=tests.length,composite=actions,cfg={id,labels,scheme,rtl,mode,composite,actions};
  const p=await browser.newPage({viewport:{width:300,height:wrapped?520:220}});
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
   await p.waitForTimeout(24);
   const data=await p.evaluate(()=>{
    const box=document.querySelector(".fui-List"),options=Array.from(document.querySelectorAll(".fui-ListItem"));
    const boxes=Array.from(document.querySelectorAll(".fui-List,.fui-ListItem,.fui-Checkbox__indicator,.fui-ListItem .fui-Button"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]});
    const active=options.indexOf(document.activeElement.closest(".fui-ListItem"));
    const state=options.map(el=>Number(el.getAttribute("aria-checked")==="true"||el.getAttribute("aria-selected")==="true")).join("");
    const sub=active<0?-1:Array.from(options[active].querySelectorAll(".fui-Button")).indexOf(document.activeElement);
    return {boxes,active,state,sub,el:document.activeElement.className,outline:getComputedStyle(document.activeElement).outline,focus:document.activeElement.tagName==="INPUT",events:window.events.join("-")};
   });
   if(key==="base")await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,target});
  };
  await run("base");
  if(wrapped){
   const rows=steps[0].boxes.filter(b=>b[0]==="fui-ListItem");
   for(const [,x,y,w,h] of rows)await run('click',[x+w/2,y+h-5]);
   if(actions){
    const controls=steps[0].boxes.filter(b=>b[0]==="fui-Button");
    const [,x,y,w,h]=controls[0];await run('click',[x+w/2,y+h-3]);
   }
  }else if(actions){
  const next=rtl?"ArrowLeft":"ArrowRight",prev=rtl?"ArrowRight":"ArrowLeft";
  for(const key of ["Tab","ArrowRight","Enter",next,"Space",next,prev,"Escape","ArrowDown","ArrowRight",next,"Enter","ArrowDown","ArrowRight","End","Home","ArrowUp","ArrowRight","Escape","Space","ArrowDown","ArrowRight","Tab","Shift+Tab"])await run(key);
  const controls=steps[0].boxes.filter(b=>b[0]==="fui-Button");
  for(const idx of [0,5,8]){
    const [,x,y,w,h]=controls[idx];
    await run("click",[x+w/2,y+h/2]);await run("move",[2,2]);await run("Escape");
  }
  }else{

  for(const k of ["Tab","Space","ArrowDown","Enter","Space","ArrowDown","Enter","ArrowDown","Enter","Space","End","Space","Space","ArrowDown","Tab","Shift+Tab","Home"])await run(k);
  const point=(i,check=false)=>{const b=steps[0].boxes.filter(b=>b[0]==="fui-ListItem")[i];return [check?(rtl?264:36):120,b[2]+b[4]/2]};
  for(const i of [3,1,2])await run("click",point(i));
  if(mode!=="none"){await run("click",point(4,true));await run("click",point(0,true))}
  await run("move",[2,2]);await run("ArrowUp");
  if(mode!=="none"){
    await run("click",point(2,true));await run("move",[2,2]);await run("ArrowUp");await run("ArrowDown");
    await run("click",point(2,true));await run("move",[2,2]);await run("ArrowDown");await run("Space");
  }

  }
  tests.push({...cfg,steps});await p.close();
 }
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
