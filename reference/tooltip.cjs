const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tooltip');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tooltip.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const side of ["above","below","before","after","above-start","below-end","above-end","below-start","before-top","before-bottom","after-top","after-bottom"])for(const dark of [false,true])for(const arrow of [false,true]){
  const rtl=dark,id=tests.length,inverted=arrow!==dark,top=side==="above"&&arrow?8:104;
  const caption=side==="below-end"?"Preview the selected file before applying changes.":"Save changes";
  const cfg={id,side,dark,rtl,arrow,inverted,caption,top};
  const p=await browser.newPage({viewport:{width:500,height:240}});
  await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector("button");
  const steps=[];
  const record=async (key,target,wait,expected)=>{
   await p.waitForTimeout(wait);
   const box=await p.evaluate(()=>{
    const el=document.querySelector(".fui-Tooltip__content");
    if(!el||getComputedStyle(el).visibility==="hidden")return null;
    const {x,y,width,height}=el.getBoundingClientRect();
    return width?[x,y,width,height,el.getAttribute("data-popper-placement")]:null;
   });
   assert.equal(!!box,expected,id+" "+key);
   if(box)await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({key,target,wait,box});return box;
  };
  const origin=[250,top+16];
  await p.mouse.move(...origin);
  await record("move",origin,75,false);
  const [x,y,w,h]=await record("wait",null,270,true);
  if(id<4){
   const content=[Math.round(x+w/2),Math.round(y+h/2)];
   await p.mouse.move(...content);await record("move",content,320,true);
   await p.mouse.move(1,1);await record("move",[1,1],70,true);
   await record("wait",null,270,false);
   await p.keyboard.press("Tab");await record("Tab",null,340,true);
   await p.keyboard.press("Escape");await record("Escape",null,60,false);
   await p.keyboard.press("Tab");await record("Tab",null,70,false);
   await p.keyboard.press("Shift+Tab");await record("Shift+Tab",null,340,true);
   await p.keyboard.press("Tab");await record("Tab",null,60,false);
  }
  console.log(id,side,steps[1].box);
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
