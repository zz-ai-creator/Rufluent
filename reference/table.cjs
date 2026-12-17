const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const provider=process.argv.includes('--provider');
const dir=path.resolve(__dirname,provider?'../.local/table-provider':'../.local/table');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'table.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:640,height:520}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const group of (provider?[[0,1],[2,3,4,5,6,7,8]]:[[0,1]]))for(const flex of [false,true])for(const rtl of [false,true])for(const scheme of group){
  const dark=scheme===1;
  const id=tests.length,steps=[];
  await p.evaluate(o=>show(o),{id,flex,dark,rtl,scheme});
  await p.waitForFunction(()=>document.querySelectorAll(".fui-Table").length===3);
  await p.evaluate(()=>document.fonts.ready);
  const record=async key=>{
   await p.waitForTimeout(55);
   const data=await p.evaluate(()=>{
    const boxes=Array.from(document.querySelectorAll(".fui-TableRow,.fui-TableHeaderCell,.fui-TableCell,.fui-TableCellLayout__media,.fui-TableHeaderCell__sortIcon"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();
     return [el.classList[0],x,y,width,height];
    });
    const sort=Array.from(document.querySelectorAll(".fui-TableHeaderCell")).findIndex(e=>["ascending","descending"].includes(e.getAttribute("aria-sort")));
    const first=Array.from(document.querySelectorAll(".fui-TableBody")).map(el=>el.querySelector(".fui-TableCellLayout__main").innerText);
    const ordered=Array.from(document.querySelectorAll(".fui-TableBody")[0].querySelectorAll(".fui-TableRow"),row=>row.querySelector(".fui-TableCellLayout__main").innerText);
    const direction=sort<0?"none":document.querySelectorAll(".fui-TableHeaderCell")[sort].getAttribute("aria-sort");
    return {boxes,sort,first,ordered,direction};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key});
  };
  await record("base");
  if(scheme>1){tests.push({id,flex,rtl,dark,scheme,steps});continue}
  for(const k of ["Tab","Enter","Space","Tab","Enter"]){
   await p.keyboard.press(k); await record(k);
  }
  assert.deepEqual(steps.map(s=>s.first[0]),["Design","Design","Assets","Export","Export","Export"]);
  tests.push({id,flex,rtl,dark,scheme,steps});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
