const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu-split',(process.env.MENU_SPLIT_SCALE||'100')+(process.env.MENU_MULTILINE==='1'?'-multi':''));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'menu-split.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const disabled of [false,true])for(const dark of [false,true]){
  const id=tests.length,rtl=dark,cfg={id,rtl,dark,disabled,multiline:process.env.MENU_MULTILINE==='1'};
  const p=await browser.newPage({deviceScaleFactor:Number(process.env.MENU_SPLIT_SCALE||100)/100,viewport:{width:300,height:220}});
  await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector(".fui-MenuList");
  const steps=[];
  const run=async (key,target)=>{
   if(key==="click")await p.mouse.click(...target);
   else if(key==="move")await p.mouse.move(...target);
   else if(key==="down")await p.mouse.down();
   else if(key==="up")await p.mouse.up();
   else if(key.startsWith('+'))await p.keyboard.down(key.slice(1));
   else if(key.startsWith('-'))await p.keyboard.up(key.slice(1));
   else if(key!=="base")await p.keyboard.press(key);
   await p.waitForTimeout(150);
   const data=await p.evaluate(()=>{
    const options=Array.from(document.querySelectorAll('[role=menuitem]'));
    const boxes=Array.from(document.querySelectorAll('.fui-MenuList,.fui-MenuSplitGroup,[role=menuitem]'),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]});
    const active=options.indexOf(document.activeElement);
    const details=Array.from(document.querySelectorAll('.fui-MenuItem__subText,.fui-MenuItem__icon,.fui-MenuItem__secondaryContent'),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height];
    });
    return {boxes,details,active,events:window.events.join("-")};
   });
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,target});
  };
  await run('base');
  const next=rtl?"ArrowLeft":"ArrowRight",prev=rtl?"ArrowRight":"ArrowLeft";
  for(const key of ["Tab","Enter","Space","ArrowDown",next,"Enter",next,prev,"Space","ArrowDown",next,"ArrowDown","Enter","ArrowUp","End","Enter","Home"])await run(key);
  for(const key of ['s','End','g','+Space','-Space','+Enter','-Enter','End','l','Enter','Space','g','Home'])await run(key);
  const items=steps[0].boxes.filter(b=>!['fui-MenuSplitGroup','fui-MenuList'].includes(b[0]));
  for(const i of [0,1,2,4,5,6]){
   const [,x,y,w,h]=items[i],pt=[Math.floor(x+w/2),y+h/2];
   for(const k of ["move","down","up"])await run(k,pt);
  }
  await run('move',[2,2]);
  console.log(id,steps.map(s=>s.active).join(','),steps.at(-1).events);
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
