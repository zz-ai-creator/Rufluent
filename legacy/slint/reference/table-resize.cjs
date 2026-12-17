const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/table-resize');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'table-resize.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:760,height:220}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const auto of [true,false])for(const rtl of [false,true])for(const dark of [false,true]){
  const id=tests.length,steps=[];
  await p.evaluate(o=>show(o),{id,dark,rtl,auto});
  await p.waitForTimeout(250);
  const record=async (key,drag)=>{
   await p.waitForTimeout(240);
   const data=await p.evaluate(()=>{
    const box=el=>{const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]};
    const boxes=Array.from(document.querySelectorAll(".fui-TableHeaderCell,.fui-TableCell,.fui-TableResizeHandle"),box);
    const widths=boxes.filter(b=>b[0]==="fui-TableHeaderCell").map(b=>b[3]);
    const active=document.activeElement;
    return {boxes,widths,sorts:window.sorts,focus:active.classList[0]||"none"};
   });
   assert.equal(data.sorts,0);
   const headers=data.boxes.filter(b=>b[0]==="fui-TableHeaderCell");
   data.boxes.filter(b=>b[0]==="fui-TableCell").forEach((b,i)=>{
    assert.equal(b[1],headers[i%3][1]);
    assert.equal(b[3],headers[i%3][3]);
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,drag});
  };
  await record("base");
  for(const [col,delta] of [[0,56],[1,-110],[0,170],[0,-140],[auto?1:2,30]]){
   const handle=p.locator(".fui-TableResizeHandle").nth(col);
   const b=await handle.boundingBox(),x=Math.round(b.x+8),y=Math.round(b.y+16);
   await p.mouse.move(x,y);await p.mouse.down();await p.mouse.move(x+delta,y);
   await p.waitForTimeout(60);await p.mouse.up();await p.mouse.move(2,2);
   await record("drag",[x,y,x+delta]);
  }
  await p.mouse.click(2,2);
  for(const key of ["Tab","F2","ArrowRight","Shift+ArrowLeft","Escape"]){
   await p.keyboard.press(key);
   await record(key);
  }
  console.log(id,steps.map(s=>s.widths.join("/")).join(" "),steps.slice(-5).map(s=>s.focus));
  assert.equal(steps[7].focus,"fui-TableResizeHandle");assert.equal(steps[9].widths[0]-steps[6].widths[0],15);
  tests.push({id,auto,rtl,dark,steps});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
