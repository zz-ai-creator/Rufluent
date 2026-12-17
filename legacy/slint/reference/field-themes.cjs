const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const grayscale=process.argv.includes('--grayscale');
const dir=path.resolve(__dirname,'../.local/field-themes',grayscale?'grayscale':'.');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'field-themes.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:grayscale?['--disable-lcd-text']:[]});
 try{
 const p=await browser.newPage({viewport:{width:990,height:600}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const input=p.locator('input');
 const tests=[];
 for(const start of [0,3,6])for(const style of ['outline','underline','filled-darker','filled-lighter','filled-darker-shadow','filled-lighter-shadow']){
  const id=tests.length;
  await p.evaluate(args=>show(...args),[start,style]);await input.first().waitFor();await p.waitForTimeout(160);
  const boxes=await p.locator('.fui-Field').evaluateAll(fs=>fs.flatMap(f=>[f,...f.querySelectorAll('label,.fui-Input,input,.fui-Field__validationMessage,.fui-Field__hint')].map(x=>{const b=x.getBoundingClientRect();return [x.classList[0],b.x,b.y,b.width,b.height]})).filter(b=>b[3]>0&&b[4]>0));
  assert.equal(boxes.length,84);
  await p.screenshot({path:path.join(dir,id+'.png')});
  tests.push({id,start,style,boxes});
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
