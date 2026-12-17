const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const images=process.argv.includes('--images');
const overlay=process.argv.includes('--overlay');
const dir=path.resolve(__dirname,'../.local/carousel'+(overlay?'-overlay':'')+(images?'-images':''));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'carousel.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const layout of (overlay?[0,1,2]:[0,1]))for(const dark of [false,true]) {
  const wide=layout!==0,expanded=layout===2;
  const id=tests.length,rtl=dark,cfg={id,overlay,expanded,images,rtl,dark,wide,circular:wide,brand:wide!==dark,play:wide};
  const p=await browser.newPage({viewport:{width:400,height:220}});
  await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector(images?".fui-CarouselNavImageButton":".fui-CarouselNavButton");
  const steps=[];
  const run=async (key,target)=>{
   if(key==="click")await p.mouse.click(...target);
   else if(key==="move")await p.mouse.move(...target);
   else if(key==="down")await p.mouse.down();
   else if(key==="up")await p.mouse.up();
   else if(key!=="base")await p.keyboard.press(key);
   await p.waitForTimeout(["Enter","Space","click","up"].includes(key)?850:130);
   await p.waitForFunction(()=>Array.from(document.querySelectorAll('.fui-CarouselCard')).some(b=>Math.abs(b.getBoundingClientRect().left-20)<0.01),null,{timeout:3500});
   const data=await p.evaluate(()=>{
    const options=Array.from(document.querySelectorAll("button"));
    const boxes=Array.from(document.querySelectorAll(".fui-CarouselViewport,.fui-CarouselNavContainer,.fui-CarouselNav,button"),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]});
    const active=options.indexOf(document.activeElement);
    const state=Array.from(document.querySelectorAll('.fui-CarouselCard')).findIndex(b=>Math.abs(b.getBoundingClientRect().left-20)<1);
    return {boxes,active,state,buttons:options.map(o=>[o.disabled,o.getAttribute('aria-disabled'),o.getAttribute('aria-pressed')]),events:window.events.join("-")};
   });
   assert.ok(data.state>=0);
   await p.screenshot({path:path.join(dir,id+"-"+steps.length+".png")});
   steps.push({...data,key,target});
  };
  await run("base");
  const next=rtl?"ArrowLeft":"ArrowRight",prev=rtl?"ArrowRight":"ArrowLeft";
  for(const key of ["Tab",...(wide?["Tab","Tab"]:[]),next,"Enter","End","Space","Home","Tab","Enter","Shift+Tab"])await run(key);
  const bs=steps[0].boxes.filter(b=>b[0].includes('Button'));
  const pos=b=>[b[1]+b[3]/2,b[2]+b[4]/2];
  const point=pos(bs.at(-3));
  for(const k of ["move","down","up"])await run(k,point);
  for(const i of [-1,-1,-6])await run('click',pos(bs.at(i)));
  if(wide)for(let i=0;i<2;i++)await run('click',pos(bs[0]));
  console.log(id,steps.map(s=>s.key+':'+s.active+'/'+s.state).join(' '),steps.at(-1).events);
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
