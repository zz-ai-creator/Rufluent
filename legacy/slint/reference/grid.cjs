const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const partial=process.argv.includes('--partial');
const plainOnly=process.argv.includes("--plain");
const traversal=process.argv.includes('--traversal');
const modes=traversal||process.argv.includes("--modes");
const dir=path.resolve(__dirname,traversal?'../.local/grid-traversal':partial?'../.local/grid-partial':plainOnly?'../.local/grid-plain':modes?'../.local/grid-modes':'../.local/grid');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'grid.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const plain of traversal?[false,true]:[plainOnly])
 for(const mode of traversal?["row_unstable","none"]:plain?["cell","composite","row_unstable","none"]:modes?["composite","row_unstable","none"]:["cell"])for(const appearance of (plain||modes)?["brand"]:["brand","neutral","none"])for(const single of [false,true])for(const rtl of [false,true])for(const dark of [false,true]){
 if(partial && (appearance!=="brand"||rtl))continue;
 if((plain||modes) && rtl!==dark)continue;
 if(appearance!=="brand" && rtl!==dark)continue;
 const staticHeader=plain&&single;
 const subtle=appearance!=="brand";
 const p=await browser.newPage({viewport:{width:624,height:222}});
 await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
  const id=tests.length,steps=[];
  await p.evaluate(o=>{document.documentElement.dir=o.rtl?"rtl":"ltr";show(o)},{traversal,partial,id,dark,rtl,single,appearance,subtle,mode,plain,staticHeader});
  await p.waitForFunction(()=>document.querySelectorAll('[role=row]').length===4);
  await p.waitForTimeout(120);
  const record=async key=>{
   await p.waitForTimeout(60);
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
    return {row,col,state,boxes,focus:active.classList[0]||"none"};
   },plain);
   if(!traversal)await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key});
  };
  await record("base");
  const next=rtl?"ArrowLeft":"ArrowRight",prev=rtl?"ArrowRight":"ArrowLeft";
  if(traversal&&plain){
   const stops=mode==='none'?3:6;
   for(const k of [...Array(stops+2).fill('Tab'),...Array(stops+1).fill('Shift+Tab'),'Tab','Enter']){
    await p.keyboard.press(k);await record(k);
   }
   await p.mouse.click(45,201);await record('Next');
   for(const k of ['Shift+Tab','Space']){await p.keyboard.press(k);await record(k)}
   await p.mouse.click(190,201);await record('Previous');
   await p.keyboard.press('Tab');await record('Tab');
  }else if(traversal){
   const keys=['Tab','Tab','Tab','Tab','Tab','Tab','Space','Shift+Tab','Shift+Tab','Shift+Tab','Shift+Tab','Shift+Tab','Tab','Enter'];
   for(const k of keys){await p.keyboard.press(k);await record(k)}
  }else if(partial){
   for(const k of ["Tab","End","ArrowLeft","Enter","Space"]){await p.keyboard.press(k);await record(k)}
  }else if(plain){
   const keys=["Tab","Space","ArrowDown","ArrowRight","Enter","ArrowDown","Control+End","Control+Home"];
   if(mode==="row_unstable"||mode==="none")keys.splice(2,0,"Tab","Shift+Tab");
   for(const k of keys){await p.keyboard.press(k);await record(k)}
  }else if(modes){
   const keys=mode==="composite"?["Tab","ArrowDown","Space","ArrowRight","ArrowRight","ArrowDown","Enter","End","Escape","ArrowDown","Home","Control+End","ArrowLeft","ArrowUp","Control+Home"]:["Tab","Tab","Tab","Tab","Tab","Space","ArrowDown","Enter","Tab","Space","Shift+Tab","Control+End","Control+Home"];
   for(const k of keys){await p.keyboard.press(k);await record(k)}
  }else for(const k of subtle ? ["Tab","ArrowDown","Space","ArrowDown","Home"] : ["Tab","Space",next,"Enter","ArrowDown","Space",next,"ArrowDown","Space","End","Home","ArrowUp","ArrowUp",prev,"Space","ArrowDown","End","ArrowDown","ArrowDown","ArrowDown","ArrowUp","Control+Home","Control+End","ArrowLeft","ArrowRight"]){
   await p.keyboard.press(k);await record(k);
  }
  const click=async (r,c)=>{
   const [,,x,y,w,h]=steps.at(-1).boxes.find(([i,j])=>i===r&&j===c);
   const target=[Math.round(x+w/2),Math.round(y+h/2)];
   await p.mouse.click(...target);await p.mouse.move(1,1);
   await record("click");steps.at(-1).target=target;
  };
  if(traversal&&plain){
   assert.equal(steps.filter(s=>s.focus==="previous").length,3);
  }else if(traversal){
   const stops=(single?3:4)+(mode==='none'?3:6);
   for(const k of [...Array(stops-1).fill('Tab'),'Space',...Array(stops).fill('Shift+Tab'),'Tab','Enter']){
    await p.keyboard.press(k);await record(k)
   }
   await p.mouse.click(45,201);await record('Next');
   for(const k of ['Shift+Tab','Shift+Tab','Tab','Tab']){await p.keyboard.press(k);await record(k)}
  }else if(partial){
   await click(0,2);await click(0,1);await click(0,2);await click(0,3);await click(0,3);
  }else if(plain){
   await click(2,2);
   for(const k of ["ArrowUp","Space","Escape"]){await p.keyboard.press(k);await record(k)}
   await click(0,2);await click(0,2);
  }else if(modes){
   await click(2,2);
   for(const k of ["ArrowDown","Space","ArrowRight","Escape"]){await p.keyboard.press(k);await record(k)}
  }else{
  await click(2,2);await click(2,2);await click(3,0);await click(3,0);
  await click(1,3);
  for(const key of ["ArrowDown","Space","Space"]){await p.keyboard.press(key);await record(key)}
  await click(0,3);await click(0,3);
  if(!single){await click(0,0);await click(0,0)}
  }
  console.log(id,mode,steps.map(s=>s.row+"."+s.col).join(" "));
  tests.push({id,partial,single,rtl,dark,appearance,subtle,mode,plain,staticHeader,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
