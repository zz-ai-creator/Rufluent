const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const grayscale=process.argv.includes('--diagnose-grayscale');
const dir=path.resolve(__dirname,'../.local/field-controls',grayscale?'grayscale':'.');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'field-controls.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:grayscale?['--disable-lcd-text']:[]});
 try{
 const p=await browser.newPage({viewport:{width:990,height:360}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const input=p.locator('input');
 const tests=[];
 for(let scheme=0;scheme<9;scheme++)for(const error of [false,true]){
  const id=tests.length;
  await p.evaluate(args=>show(...args),[scheme,error]);await input.first().waitFor();await p.waitForTimeout(160);
  const boxes=await p.locator('.fui-Field').evaluateAll(fs=>fs.flatMap(f=>[f,...f.querySelectorAll('label,.fui-Input,.fui-Select,.fui-SearchBox,.fui-Field__validationMessage,.fui-Field__hint')].map(x=>{const b=x.getBoundingClientRect();return [x.classList[0],b.x,b.y,b.width,b.height]})).filter(b=>b[3]>0&&b[4]>0));
  assert.deepEqual(boxes.filter(b=>['fui-Input','fui-SearchBox','fui-Select'].includes(b[0])).map(b=>b[4]),[24,32,24,32,32,32,40,32,40]);
  assert.equal(boxes.length,error?45:36);
  const controls=await p.locator('input,select').evaluateAll(els=>els.map(el=>[el.required,el.getAttribute('aria-invalid'),!!el.getAttribute('aria-describedby')]));
  assert.equal(controls.length,9);
  for(const state of controls)assert.deepEqual(state,[error,error?'true':null,true]);
  await p.screenshot({path:path.join(dir,id+'.png')});
  tests.push({id,scheme,error,boxes});
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
