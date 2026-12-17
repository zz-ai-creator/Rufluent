const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'provider-react.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage({viewport:{width:720,height:300}});
  await page.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await page.addScriptTag({content:code});
  for(let i=0;i<7;i++)for(let r=0;r<2;r++){
   await page.evaluate(cfg=>show(cfg),{i,r});
   await page.waitForSelector('[data-card]');
   await page.evaluate(async()=>{await document.fonts.ready;await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))});
   await page.waitForTimeout(240);
   const boxes=await page.evaluate(()=>Array.from(document.querySelectorAll('[data-card]>*'),e=>{
    const {x,y,width,height}=e.getBoundingClientRect(),s=getComputedStyle(e);
    return {text:e.textContent,x,y,width,height,dir:s.direction,font:s.fontFamily,align:s.textAlign,color:s.color};
   }));
   const file=path.join(dir,'react-'+i+'-'+r);
   fs.writeFileSync(file+'.json',JSON.stringify(boxes,null,2));
   await page.screenshot({path:file+'.png'});
  }
 }finally{await browser.close()}
})()
