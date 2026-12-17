const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tags');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tags.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const rtl of [false,true]){
 const p=await browser.newPage({viewport:{width:960,height:504}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 p.setDefaultTimeout(2500);
 for(const dark of [false,true])for(const circular of [false,true]){
  const id=tests.length;
  tests.push({id,dark,rtl,circular});
  await p.evaluate(o=>show(o),tests[id]);
  await p.locator(`[data-id="${id}"]`).waitFor();
  const rects=await p.locator(".fui-Tag").evaluateAll(els=>els.map(el=>{
   const {x,y,width,height}=el.getBoundingClientRect();
   return [x,y,width,height];
  }));
  assert.equal(rects.length,76);
  fs.writeFileSync(path.join(dir,id+".json"),JSON.stringify(rects));
  await p.screenshot({path:path.join(dir,id+".png")});
 }
 await p.evaluate(rtl=>show({rtl,id:"group",groupOnly:true}),rtl);
 await p.locator('[data-id="group"]').waitFor();
 await p.waitForTimeout(200);
 const key=async(k,name)=>{
   await p.keyboard.press(k);await p.waitForTimeout(80);
   assert.equal(await p.evaluate(()=>document.activeElement.textContent),name,k);
 };
 await key("Tab","Alpha");
 await key(rtl?"ArrowRight":"ArrowLeft","Delta");
 await key(rtl?"ArrowLeft":"ArrowRight","Alpha");
 await key("ArrowDown","Gamma");
 await p.screenshot({path:path.join(dir,"focus-"+Number(rtl)+".png")});
 await key("Delete","Delta");
 await key("Backspace","Alpha");
 await p.keyboard.press("Space");
 await p.waitForTimeout(100);
 assert.deepEqual(await p.locator(".fui-Tag").allTextContents(),["Beta"]);
 await p.evaluate(rtl=>show({rtl,id:"pointer",groupOnly:true}),rtl);
 await p.locator('[data-id="pointer"]').waitFor();
 const point=x=>rtl?960-x:x;
 await p.mouse.click(point(120),466);
 assert.equal(await p.locator(".fui-Tag").count(),4);
 await p.mouse.move(point(253),466);
 for(const state of ["hover","down"]){
   if(state==="down")await p.mouse.down();
   await p.screenshot({path:path.join(dir,state+"-"+Number(rtl)+".png")});
 }
 await p.mouse.up();
 await p.waitForTimeout(100);
 assert.deepEqual(await p.locator(".fui-Tag").allTextContents(),["Alpha","Beta","Delta"]);
 await p.mouse.click(point(42),466);
 await p.waitForTimeout(100);
 assert.deepEqual(await p.locator(".fui-Tag").allTextContents(),["Beta","Delta"]);
 await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
