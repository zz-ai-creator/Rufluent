const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tab-transition');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tab-replace.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{

 const samples=[];
 for(const rtl of [false,true])for(const vertical of [false,true]){
   const page=await browser.newPage({viewport:{width:500,height:400}});
   await page.setContent('<div id="root"></div>');
   await page.addScriptTag({content:code});
   await page.evaluate(o=>show(o),{order:'BiW',rtl,vertical});
   await page.locator('[role=tablist]').evaluate((el,v)=>Object.assign(el.style,{
     position:'absolute',left:'32px',top:'32px',width:v?'140px':'328px'
   }),vertical);
   const clip=vertical?{x:rtl?167:30,y:0,width:7,height:400}:{x:0,y:71,width:500,height:7};
   const save=async()=>page.screenshot({clip,path:path.join(dir,'strip-'+samples.length+'.png')});
   const tabs=page.locator('[role=tab]');
   await tabs.first().waitFor();
   await tabs.evaluateAll(els=>els.forEach((el,i)=>el.style[el.parentElement.getAttribute('aria-orientation')==='vertical'?'height':'width']=[80,152,96][i]+'px'));
   const boxes=await tabs.evaluateAll((els,v)=>els.map(el=>{
     const r=el.getBoundingClientRect();
     return v?[r.y,r.height]:[r.x,r.width];
   }),vertical);
   for(const idx of [1,2,0]){
     await tabs.nth(idx).click();
     await page.waitForFunction(()=>document.getAnimations().some(a=>a.transitionProperty==='transform'),null,{timeout:1800});
     await page.evaluate(()=>{
       window.motion=document.getAnimations().find(a=>a.transitionProperty==='transform');
       motion.pause();
     });
     await page.mouse.move(1,1);
     for(const elapsed of (idx===1?[0,10,30]:[0,10,25,50,75,100,150,200,250,300])){
       const expected=await tabs.nth(idx).evaluate((el,{elapsed,vertical})=>{
         motion.currentTime=elapsed;
         const m=new DOMMatrix(getComputedStyle(el,'::after').transform);
         const r=el.getBoundingClientRect();
         return vertical?[r.y+m.f,r.height*m.d]:[r.x+m.e,r.width*m.a];
       },{elapsed,vertical});
       await save();
       samples.push({rtl,vertical,idx,elapsed,expected,boxes});
     }
   }
   await page.emulateMedia({reducedMotion:'reduce'});
   for(const idx of [1,2,0]){
     await tabs.nth(idx).click();
     await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
     const reduced=await tabs.nth(idx).evaluate((el,vertical)=>{
       const style=getComputedStyle(el,'::after');
       const m=new DOMMatrix(style.transform);
       const r=el.getBoundingClientRect();
       return {transition:style.transitionProperty,expected:vertical?[r.y+m.f,r.height*m.d]:[r.x+m.e,r.width*m.a]};
     },vertical);
     assert.equal(reduced.transition,'none');
     assert.deepEqual(reduced.expected,boxes[idx]);
     await page.mouse.move(1,1);
     await save();
     samples.push({rtl,vertical,idx,elapsed:0,expected:reduced.expected,boxes,reduced:true});
   }
   await page.close();
 }
 assert.equal(samples.length,104);
 fs.writeFileSync(path.join(dir,'motion.json'),JSON.stringify(samples));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
