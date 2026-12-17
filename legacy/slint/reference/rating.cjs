const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/rating');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'rating.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({locale:"en-US",viewport:{width:776,height:256}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const input=p.locator('input');
 await input.first().waitFor({state:"attached"});
 for(const dark of [false,true])for(const color of ['neutral','brand','marigold']){
  await p.evaluate(args=>show(...args),[dark,color]);await p.waitForTimeout(130);
  const name=[+dark,color].join('-');
  await p.screenshot({path:path.join(dir,name+'.png')});
  assert.equal(await p.locator('.fui-RatingItem').count(),60);
  await p.mouse.move(77,210);
  await p.screenshot({path:path.join(dir,'hover-'+name+'.png')});
  await p.mouse.move(0,0);
 }
 for(const [key,value,change] of [['Tab',3.5],['ArrowRight',4,4],['ArrowRight',4.5,4.5],['ArrowRight',5,5],['ArrowDown',.5,.5],['ArrowLeft',5,5],['Space',5],['Home',5],['End',5],['Delete',5],['Tab',1],['Space',1,1]]){
  await p.keyboard.press(key);
  if(key==='ArrowLeft')await p.screenshot({path:path.join(dir,'keyboard.png')});
  assert.deepEqual(await p.evaluate(()=>[Number(document.activeElement.value),changes.splice(0)]),[value,change?[change]:[]]);
 }
 for(const x of [77,77,93,155])await p.mouse.click(x,210);
 assert.deepEqual(await p.evaluate(()=>changes.splice(0)),[2.5,3,5]);
 await p.mouse.move(0,0);
 await p.evaluate(()=>show(false,'brand',true));
 await p.waitForTimeout(180);
 await p.screenshot({path:path.join(dir,'rtl.png')});
 await p.mouse.click(20,210);
 await p.keyboard.press('ArrowRight');
 assert.deepEqual(await p.evaluate(()=>changes.splice(0)),[5,4.5]);
 }finally{await browser.close()}
})();
