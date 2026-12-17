const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/interaction-tags');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'interaction-tags.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const rtl of [false,true]){
 const p=await browser.newPage({viewport:{width:1120,height:432}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 p.setDefaultTimeout(2500);
 for(const dark of [false,true])for(const circular of [false,true]){
  const id=tests.length;
  tests.push({id,dark,rtl,circular});
  await p.evaluate(o=>show(o),tests[id]);
  await p.locator(`[data-id="${id}"]`).waitFor();
  const rects=await p.locator(".fui-InteractionTagPrimary,.fui-InteractionTagSecondary").evaluateAll(els=>els.map(el=>{
   const {x,y,width,height}=el.getBoundingClientRect();
   return [x,y,width,height];
  }));
  assert.equal(rects.length,135);
  fs.writeFileSync(path.join(dir,id+".json"),JSON.stringify(rects));
  await p.screenshot({path:path.join(dir,id+".png")});
 }
 await p.evaluate(rtl=>show({rtl,id:"live"}),rtl);
 await p.locator('[data-id="live"]').waitFor();
 await p.waitForTimeout(150);
 const snap=async state=>{await p.waitForTimeout(60);await p.screenshot({path:path.join(dir,state+"-"+Number(rtl)+".png")})};
 await p.keyboard.press("Tab");
 await snap("primary");
 await p.keyboard.press("Delete");
 assert.deepEqual(await p.evaluate(()=>events),[]);
 await p.keyboard.press("Enter");
 await snap("select");
 await p.keyboard.press("Space");
 await p.keyboard.press("Tab");
 await snap("secondary");
 await p.keyboard.press("Space");
 assert.deepEqual(await p.evaluate(()=>events),["main","main","remove"]);
 await p.evaluate(rtl=>show({rtl,id:"hover"}),rtl);
 await p.locator('[data-id="hover"]').waitFor();
 for(const row of [0,1,2])for(const part of [0,1]){
   const x=(rtl?[65,24]:[38,86])[part],y=24+row*48;
   await p.mouse.move(x,y);await snap("over"+row+part);
   await p.mouse.down();await snap("press"+row+part);
   await p.mouse.move(1100,420);await p.mouse.up();
 }
 await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
