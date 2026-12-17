const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/grid-resize');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'grid.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:760,height:220}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const auto of [true,false])for(const rtl of [false,true])for(const plain of [true,false]){
  const id=tests.length,steps=[],dark=rtl;
  await p.evaluate(o=>{document.documentElement.dir=o.rtl?"rtl":"ltr";show(o)},{id,dark,rtl,auto,plain,resize:true});
  await p.waitForTimeout(250);
  const record=async (key,drag)=>{
   await p.waitForTimeout(240);
   const data=await p.evaluate(()=>{
    const box=el=>{const {x,y,width,height}=el.getBoundingClientRect();return [Array.from(el.classList).find(c=>c.startsWith("fui-DataGrid")||c==="fui-TableResizeHandle"),x,y,width,height]};
    const boxes=Array.from(document.querySelectorAll(".fui-DataGridHeaderCell,.fui-DataGridCell,.fui-TableResizeHandle,.fui-DataGridSelectionCell"),box);
    const widths=boxes.filter(b=>b[0]==="fui-DataGridHeaderCell").map(b=>b[3]);
    const active=document.activeElement;
    const row=Array.from(document.querySelectorAll("[role=row]")).indexOf(active.closest("[role=row]"));
    const cell=active.closest(".fui-DataGridCell,.fui-DataGridHeaderCell");
    const col=cell?Array.from(cell.parentElement.querySelectorAll(".fui-DataGridCell,.fui-DataGridHeaderCell")).indexOf(cell)+1:-1;
    const state=Array.from(document.querySelectorAll(".fui-DataGridBody [role=row]"),r=>r.querySelector(".fui-DataGridCell").innerText[0]+Number(r.getAttribute("aria-selected")==="true")).join("");
    return {row,col,state,boxes,widths,sorts:document.querySelectorAll("[aria-sort=ascending],[aria-sort=descending]").length,focus:active.classList[0]||"none"};
   });
   assert.equal(data.sorts,steps.length>=10?1:0);
   assert.equal(data.state.length,6);
   if(steps.length>=6)assert.deepEqual(data.widths,steps[5].widths);
   const headers=data.boxes.filter(b=>b[0]==="fui-DataGridHeaderCell");
   data.boxes.filter(b=>b[0]==="fui-DataGridCell").forEach((b,i)=>{
    assert.equal(b[1],headers[i%3][1]);
    assert.equal(b[3],headers[i%3][3]);
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,drag});
  };
  await record("base");
  for(const [col,delta] of [[0,56],[1,-110],[0,74],[0,-106],[auto?1:2,30]]){
   const handle=p.locator(".fui-TableResizeHandle").nth(col);
   const b=await handle.boundingBox(),x=Math.round(b.x+8),y=Math.round(b.y+16);
   await p.mouse.move(x,y);await p.mouse.down();await p.mouse.move(x+delta,y);
   await p.waitForTimeout(60);await p.mouse.up();await p.mouse.move(2,2);
   await record("drag",[x,y,x+delta]);
  }
  const cell=steps.at(-1).boxes.filter(b=>b[0]==="fui-DataGridCell")[1];
  const x=cell[1]+4,y=cell[2]+18;
  await p.mouse.click(x,y);await p.mouse.move(2,2);await record("click",[x,y]);
  for(const key of ["ArrowDown","ArrowUp","ArrowUp","Enter","Enter","ArrowDown"]){
   await p.keyboard.press(key);await record(key);
  }
  console.log(id,steps.map(s=>s.widths.join("/")).join(" "),steps.map(s=>s.row+"."+s.col).join(" "));
  tests.push({id,auto,rtl,dark,plain,steps});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
