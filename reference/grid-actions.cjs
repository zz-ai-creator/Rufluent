const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const plain=false;
const dir=path.resolve(__dirname,'../.local/grid-actions');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'grid-actions.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const single of [false,true])for(const rtl of [false,true]){
 const dark=rtl,appearance="brand",mode="cell",subtle=false,staticHeader=false;
 const p=await browser.newPage({viewport:{width:624,height:222}});
 await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
  const id=tests.length,steps=[];
  await p.evaluate(o=>{document.documentElement.dir=o.rtl?"rtl":"ltr";show(o)},{id,dark,rtl,single,appearance,subtle,mode,plain,staticHeader});
  await p.waitForFunction(()=>document.querySelectorAll('[role=row]').length===4);
  await p.waitForTimeout(120);
  const record=async key=>{
   await p.waitForTimeout(150);
   const data=await p.evaluate(plain=>{
    const rows=Array.from(document.querySelectorAll("[role=row]"));
    const active=document.activeElement;
    const row=rows.indexOf(active.closest("[role=row]"));
    const cells=r=>Array.from(r.querySelectorAll("[role=gridcell],[role=columnheader]"));
    const index=row<0?-1:cells(rows[row]).indexOf(active.closest("[role=gridcell],[role=columnheader]"));
    const col=index<0?index:index+Number(plain);
    const state=rows.slice(1).map(r=>cells(r)[plain?0:1].innerText[0]+Number(r.getAttribute("aria-selected")==="true")).join("");
    const boxes=rows.flatMap((r,j)=>cells(r).map((el,k)=>{
     const {x,y,width,height}=el.getBoundingClientRect();
     return [j,k+Number(plain),x,y,width,height];
    }));
    const buttons=Array.from(document.querySelectorAll(".fui-DataGridBody .fui-Button"));
    const controls=buttons.map(el=>{const {x,y,width,height}=el.getBoundingClientRect();return [x,y,width,height]});
    return {row,col,state,boxes,controls,action:buttons.indexOf(active),events:window.events.join("-"),focus:active.classList[0]||"none"};
   },plain);
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key});
  };
  await record("base");
  const press=async key=>{await p.keyboard.press(key);await record(key)};
  await press("Tab");
  if(!single)await press(rtl?"Control+End":"ArrowRight");
  if(!single&&rtl){await p.mouse.click(550,74);await p.mouse.move(1,1);await record("click");steps.at(-1).target=[550,74]}
  else await press("ArrowDown");
  for(const k of ["Enter","Enter","Tab","Space","Tab","Tab","Shift+Tab","Escape","ArrowDown","Enter","Tab","Enter","Tab","Escape","Space"])await press(k);
  for(const idx of [0,5,7]){
   const [x,y,w,h]=steps.at(-1).controls[idx],target=[x+w/2,y+h/2];
   await p.mouse.click(...target);await p.mouse.move(1,1);await record("click");steps.at(-1).target=target;
   await press("Escape");
  }
  console.log(id,steps.map(s=>s.row+"."+s.col+"."+s.action).join(" "),steps.at(-1).events);
  tests.push({id,single,rtl,dark,appearance,subtle,mode,plain,staticHeader,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
