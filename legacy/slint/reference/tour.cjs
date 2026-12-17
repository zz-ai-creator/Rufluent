const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/tour');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tour.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const brand of [false,true])for(const offset of [false,true])for(const count of [false,true])for(const rtl of [false,true]){
 const cfg={dark,brand,offset,rtl,count};
 const p=await browser.newPage({viewport:{width:416,height:340}});
 p.on('pageerror',err=>console.error(err.message));
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);await p.getByText("Explore").click();await p.mouse.move(8,8);
 await p.waitForSelector('.fui-TeachingPopoverSurface',{timeout:2500});
 await p.waitForTimeout(520);
 for(let page=0;page<3;page++){
 const id=tests.length;
 await p.mouse.move(8,8);await p.waitForTimeout(300);
 const boxes=await p.evaluate(()=>[...document.querySelectorAll('[class*="fui-Teaching"],.fui-Button')].filter(e=>e.getBoundingClientRect().height).map(e=>{
 const {x,y,width,height}=e.getBoundingClientRect();
 return [e.classList[0],x,y,width,height];
 }));
 await p.screenshot({path:path.join(dir,id+'.png')});
 tests.push({...cfg,id,page,boxes});
 await p.getByText(page===2?'Done':'Next',{exact:true}).click({timeout:2000});
 }
 await p.locator('.fui-TeachingPopoverSurface').waitFor({state:'hidden',timeout:2500});
 const assert=require('node:assert/strict');
 assert.equal(await p.evaluate(()=>finished.value),'Sharing');
 if(tests.length===3){
  await p.getByText('Explore').click();
  const dots=p.locator('.fui-TeachingPopoverCarouselNavButton');
  await dots.nth(2).click();
  assert.equal(await p.evaluate(()=>current),'Sharing');
  for(const name of ['Shortcuts','Workspace']){
   await p.getByText('Back',{exact:true}).click();
   assert.equal(await p.evaluate(()=>current),name);
  }
  await p.getByText('Skip',{exact:true}).click();
  await p.locator('.fui-TeachingPopoverSurface').waitFor({state:'hidden',timeout:2500});
  assert.equal(await p.evaluate(()=>finished.value),'Workspace');
 }
 await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
