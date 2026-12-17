const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/table-select');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'table-select.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:640,height:560}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const flex of [false,true])for(const rtl of [false,true])for(const dark of [false,true]){
  const id=tests.length,steps=[];
  await p.evaluate(o=>show(o),{id,flex,dark,rtl});
  await p.waitForFunction(()=>document.querySelectorAll(".fui-Table").length===6);
  await p.evaluate(()=>document.fonts.ready);
  const record=async (target=null)=>{
   if(target){await p.mouse.click(...target);await p.mouse.move(1,1)}
   await p.waitForTimeout(65);
   const data=await p.evaluate(()=>{
    const tables=Array.from(document.querySelectorAll(".fui-Table"));
    const state=tables.map(t=>Array.from(t.querySelectorAll(".fui-TableBody .fui-TableRow"),r=>r.querySelector(".fui-TableCell").innerText[0]+Number(r.getAttribute("aria-selected")==="true")).join(""));
    const boxes=Array.from(document.querySelectorAll(".fui-TableRow,.fui-TableSelectionCell,.fui-Checkbox__indicator,.fui-Radio__indicator"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();
     return [el.classList[0],x,y,width,height];
    });
    return {boxes,state:state.join("/")};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,target});
  };
  await record();
  for(const [table,row,body] of [[0,1],[0,0,true],[0,0],[0,2,true],[0,0],[0,0],[1,2],[1,1,true],[1,0,true],[2,1,true],[3,3],[4,2],[5,2]]){
   const el=p.locator(".fui-Table").nth(table).locator(".fui-TableRow").nth(row).locator(body?row?".fui-TableCell":".fui-TableHeaderCell":".fui-TableSelectionCell");
   const {x,y,width,height}=await el.boundingBox();
   await record([Math.round(x+width/2),Math.round(y+height/2)]);
  }
  tests.push({id,flex,rtl,dark,steps});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
