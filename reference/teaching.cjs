const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/teaching');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'teaching.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const brand of [false,true])for(const vertical of [false,true])for(const rtl of [false,true]){
 const id=tests.length,cfg={id,dark,brand,vertical,rtl};
 const p=await browser.newPage({viewport:{width:416,height:340}});
 p.on('pageerror',err=>console.error(err.message));
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);await p.getByText("Explore").click();await p.mouse.move(8,8);
 await p.waitForSelector('.fui-TeachingPopoverSurface',{timeout:2500});
 await p.waitForTimeout(520);
 const boxes=await p.evaluate(()=>[...document.querySelectorAll('[class*="fui-Teaching"]')].filter(e=>e.getBoundingClientRect().height).map(e=>{
 const {x,y,width,height}=e.getBoundingClientRect();
 return [e.classList[0],x,y,width,height];
 }));
 await p.screenshot({path:path.join(dir,id+'.png')});
 if(id===0){
  const assert=require('node:assert/strict');
  const panel=p.locator('.fui-TeachingPopoverSurface');
  await p.locator('.fui-TeachingPopoverHeader__dismissButton').click();
  await panel.waitFor({state:'hidden',timeout:2500});
  await p.getByText('Explore').click();
  await panel.waitFor();await p.waitForTimeout(550);
  for(const [index,part] of ['dismiss','Got it','Later','dismiss','Got it'].entries()){
   assert.equal(await p.evaluate(()=>document.activeElement.getAttribute('aria-label')||document.activeElement.textContent),part);
   if(index<4)await p.keyboard.press('Tab');
  }
  await p.keyboard.press('Enter');await p.waitForTimeout(350);assert(await panel.isVisible());
  await p.getByText('Later').click();await panel.waitFor({state:'hidden',timeout:2500});
  await p.reload();await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show({...o,single:true}),cfg);
  await p.getByText('Got it').click({timeout:3000});await panel.waitFor({state:'hidden',timeout:2500});
 }
 tests.push({...cfg,boxes});await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
