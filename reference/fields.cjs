const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/fields');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'fields.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:990,height:600}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const input=p.locator('input');
 await input.first().waitFor();
 for(const dark of [false,true])for(const style of ['outline','underline','filled-darker','filled-lighter','filled-darker-shadow','filled-lighter-shadow'])for(const layout of ['vertical','horizontal']){
  await p.evaluate(args=>show(...args),[dark,style,layout]);await p.waitForTimeout(130);
  const name=[+dark,style,layout].join('-');
  const data=await p.locator('.fui-Field').evaluateAll(fs=>fs.map(f=>[f,...f.querySelectorAll('label,.fui-Input,input,.fui-Field__validationMessage,.fui-Field__hint')].map(x=>{const b=x.getBoundingClientRect();return [b.x,b.y,b.width,b.height]})));
  fs.writeFileSync(path.join(dir,name+'.json'),JSON.stringify(data));
  assert.equal(data.length,15);
  await p.screenshot({path:path.join(dir,name+'.png')});
 }
 assert.deepEqual(await p.locator('.fui-Input').evaluateAll(nodes=>[0,5,10].map(i=>{const n=nodes[i];n.style.width='max-content';const w=n.getBoundingClientRect().width;n.style.width='';return w})),[163,185,219]);
 await p.locator('label').nth(1).click();
 assert(await input.nth(1).evaluate(x=>x===document.activeElement&&x.required&&x.getAttribute('aria-invalid')==='true'));
 await p.keyboard.type('Alex');assert.equal(await p.evaluate(()=>edits.at(-1)),'Alex');
 await p.locator('label').nth(4).click({force:true});assert(await input.nth(4).isDisabled());
 }finally{await browser.close()}
})();
