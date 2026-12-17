const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'cascade.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:640,height:320}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const trigger=p.getByRole('button'),menu=p.getByRole('menu');
 for(const dark of [false,true]){
  await p.evaluate(d=>renderMenu(d),dark);
  await trigger.press('ArrowDown');
  for(const [key,count,label] of [['ArrowDown',1,'Export'],['ArrowRight',2,'Image'],['ArrowDown',2,'Video'],['ArrowRight',3,'MP4'],['ArrowLeft',2,'Video'],['Escape',1,'Export'],['Escape',0,'File']]){
   await p.waitForTimeout(140);await p.keyboard.press(key);await p.waitForTimeout(180);
   assert.equal(await menu.count(),count);assert.equal(await p.evaluate(()=>document.activeElement.innerText),label);
  }
  await trigger.click();
  for(const name of ['Export','Video']){await p.getByText(name,{exact:true}).hover();await p.waitForTimeout(1050)}
  assert.deepEqual(await menu.evaluateAll(xs=>xs.map(x=>{const b=x.getBoundingClientRect();return [b.x,b.y,b.width,b.height].map(Math.round)})),[[37,69,170,100],[212,108,170,100],[387,147,170,66]]);
  await p.screenshot({path:path.join(dir,'cascade-react-'+Number(dark)+'.png')});
  await p.getByText('WebM').click();assert.deepEqual(await p.evaluate(()=>chosen.splice(0)),['WebM']);
 }
 }finally{await browser.close()}
})();
