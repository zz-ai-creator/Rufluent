const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'menu-choice.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:300,height:420}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const trigger=p.getByRole('button'),menu=p.getByRole('menu');
 for(const dark of [false,true]){
  await p.evaluate(d=>renderMenu(d),dark);
  await trigger.click();await menu.waitFor();await p.waitForTimeout(520);
  await p.mouse.move(0,0);await p.waitForTimeout(220);
  await p.screenshot({path:path.join(dir,'choice-react-'+Number(dark)+'.png')});
  const rows=p.locator('[role^=menuitem]');
  assert.deepEqual(await rows.evaluateAll(xs=>xs.map(x=>x.getAttribute('aria-checked'))),['true','false','false','true','false','true']);
  for(const [name,open,group,values] of [['Guides',true,'view',['grid','guides']],['Grid',true,'view',['guides']],['Dark',false,'mode',['dark']],['Dark',false,'mode',['dark']],['Live preview',true,'live',[]]]){
   if(!await menu.isVisible())await trigger.click();
   await p.getByText(name,{exact:true}).click();
   await p.waitForTimeout(250);
   assert.equal(await menu.isVisible(),open);
   assert.deepEqual(await p.evaluate(()=>changes.splice(0)),[[group,values]]);
  }
  await p.mouse.move(0,0);await p.waitForTimeout(250);
  await p.screenshot({path:path.join(dir,'changed-react-'+Number(dark)+'.png')});
  assert.deepEqual(await rows.evaluateAll(xs=>xs.map(x=>x.getAttribute('aria-checked'))),['false','true','false','false','true','false']);
 }
 }finally{await browser.close()}
})();
