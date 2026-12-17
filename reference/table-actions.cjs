const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/table-actions');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'table-actions.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:560,height:520}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const flex of [false,true])for(const rtl of [false,true])for(const dark of [false,true]){
  const id=tests.length,steps=[];
  await p.evaluate(o=>show(o),{id,flex,dark,rtl});
  await p.waitForFunction(()=>document.querySelectorAll(".fui-Table").length===3);
  await p.evaluate(()=>document.fonts.ready);
  const record=async(key,target)=>{
   await p.waitForTimeout(115);
   const data=await p.evaluate(()=>{
    const boxes=Array.from(document.querySelectorAll(".fui-TableRow,.fui-TableCellActions,.fui-Button"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();
     return [el.classList[0],x,y,width,height,Number(getComputedStyle(el.closest(".fui-TableCellActions")||el).opacity)];
    });
    return {boxes,state:"Start"+log.join("-"),focus:Array.from(document.querySelectorAll(".fui-Button")).indexOf(document.activeElement)};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,target});
  };
  await record("base");
  for(const key of ["Tab","Enter","Tab","Space","Tab","Tab","Tab","Shift+Tab"]){
   await p.keyboard.press(key);await record(key);
  }
  for(const idx of [3,4,5,12,23,-1]){
   const el=idx<0?p.locator(".fui-TableCell").nth(1):p.locator(".fui-Button").nth(idx);
   const b=await el.boundingBox(),target=[Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)];
   await p.mouse.click(...target);await p.mouse.move(1,1);await record("click",target);
  }
  console.log(id,steps.map(s=>s.focus),steps.at(-1).state);
  tests.push({id,dark,rtl,flex,steps});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
