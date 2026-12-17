const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/table-combined');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'table-combined.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:560,height:180}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const flex of [false,true])for(const rtl of [false,true])for(const dark of [false,true]){
  const id=tests.length,steps=[];
  await p.evaluate(o=>show(o),{id,flex,dark,rtl});
  await p.waitForFunction(()=>document.querySelectorAll(".fui-Table").length===1);
  await p.evaluate(()=>document.fonts.ready);
  const record=async(key,target)=>{
   await p.waitForTimeout(90);
   const data=await p.evaluate(()=>{
    const boxes=Array.from(document.querySelectorAll(".fui-TableRow,.fui-TableSelectionCell,.fui-Checkbox__indicator,.fui-Button,.fui-TableHeaderCell"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();
     return [el.classList[0],x,y,width,height];
    });
    const state=Array.from(document.querySelectorAll(".fui-TableBody .fui-TableRow"),r=>r.querySelector(".fui-TableCell").innerText.trim()[0]+Number(r.getAttribute("aria-selected")==="true")).join("")+"/"+log.join("-");
    const el=document.activeElement;
    const focus=el.closest(".fui-TableHeaderCell")?"File":el.getAttribute("aria-label")||"none";
    return {boxes,state,focus};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,target});
  };
  await record("base");
  for(const key of ["Tab","Space","Space","Tab","Tab","Space","Tab","Enter","Tab","Space","Tab","Tab","Space","Shift+Tab"]){
   await p.keyboard.press(key);await record(key);
  }
  for(const [sel,i] of [[".fui-TableHeaderCell",0],[".fui-Button",3],[".fui-TableCell",1],[".fui-TableSelectionCell",0],[".fui-TableCell",5]]){
   const b=await p.locator(sel).nth(i).boundingBox(),target=[Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)];
   await p.mouse.click(...target);await p.mouse.move(1,1);await record("click",target);
  }
  console.log(id,steps.map(s=>s.focus).join(" "));
  tests.push({id,dark,rtl,flex,steps});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
