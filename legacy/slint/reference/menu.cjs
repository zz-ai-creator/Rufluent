const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'menu.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:300,height:260}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const trigger=p.getByRole('button'),menu=p.getByRole('menu');
 for(const dark of [false,true]){
  await p.evaluate(d=>renderMenu(d),dark);
  await trigger.click();await menu.waitFor();await p.waitForTimeout(520);
  await p.mouse.move(0,0);await p.waitForTimeout(220);
  await p.screenshot({path:path.join(dir,'react-'+Number(dark)+'.png')});
  const rect=await menu.boundingBox();
  assert.equal(rect.width,186);assert.equal(Math.round(rect.height),134);
  await p.keyboard.press('Escape');await menu.waitFor({state:'hidden'});
  await trigger.press('ArrowDown');await menu.waitFor();
  for(const [key,expected] of [['','Save'],['ArrowDown','Save as'],['ArrowDown','Save all'],['Enter','Save all'],['ArrowDown','Export'],['End','Export'],['Home','Save'],['ArrowUp','Export'],['s','Save']]){
   if(key)await p.keyboard.press(key);
   await p.waitForTimeout(60);
   assert.equal(await p.evaluate(()=>document.activeElement.innerText),expected);
  }
  await p.keyboard.press('End');await p.keyboard.press('Enter');
  await menu.waitFor({state:'hidden'});
  await trigger.click();await p.getByRole('menuitem',{name:'Save as'}).click();
  await menu.waitFor({state:'hidden'});
  assert.deepEqual(await p.evaluate(()=>chosen.splice(0)),['Export','Save as']);
 }
 }finally{await browser.close()}
})();
