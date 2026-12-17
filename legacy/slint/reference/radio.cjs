const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/radio');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'radio.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:996,height:480}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const input=p.locator('input');
 await input.first().waitFor();
 for(const dark of [false,true]){
  await p.evaluate(d=>show(d),dark);await p.waitForTimeout(180);
  await p.screenshot({path:path.join(dir,+dark+'.png')});
  const data=await p.locator('.fui-Radio').evaluateAll(nodes=>nodes.map(n=>[n,n.querySelector('.fui-Radio__indicator'),n.querySelector('label')].map(x=>{const b=x.getBoundingClientRect();return [b.x,b.y,b.width,b.height]})));
  fs.writeFileSync(path.join(dir,+dark+'.json'),JSON.stringify(data));
  assert.equal(data.length,36);
  await p.keyboard.press('Tab');
  for(const [key,index,value] of [['ArrowRight',1,'night'],['ArrowDown',3,'auto'],['ArrowDown',0,'day'],['ArrowLeft',3,'auto'],['Home',3],['End',3],['Tab',8],['Space',8,'day']]){
   await p.keyboard.press(key);
   assert.deepEqual(await p.evaluate(()=>[Array.from(document.querySelectorAll('input')).indexOf(document.activeElement),changes.splice(0)]),[index,value?[value]:[]]);
  }
  await p.screenshot({path:path.join(dir,'focus-'+Number(dark)+'.png')});
  await p.locator('.fui-Radio label').nth(13).click();
  await p.locator('.fui-Radio label').nth(13).click();
  await p.locator('.fui-Radio label').nth(27).click();
  assert.deepEqual(await p.evaluate(()=>changes.splice(0)),['night','auto']);
  for(const [x,kind] of [[32,'unchecked'],[32,'checked']]){
   await p.mouse.move(x,32);
   await p.waitForTimeout(120);
   await p.screenshot({path:path.join(dir,kind+'-hover-'+Number(dark)+'.png')});
   await p.mouse.down();await p.waitForTimeout(100);
   await p.screenshot({path:path.join(dir,kind+'-pressed-'+Number(dark)+'.png')});
   await p.mouse.up();
  }
  assert.deepEqual(await p.evaluate(()=>changes.splice(0)),['day']);
  await p.mouse.move(0,0);
 }
 }finally{await browser.close()}
})();
