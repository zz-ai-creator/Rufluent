const vmUtf8=require('../tools/utf8.cjs');
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/persona-wrap');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'persona-wrap.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const gray=process.argv.includes('--grayscale');
 const browser=await chromium.launch({channel:'chrome',args:gray?['--disable-lcd-text']:[]});
 try{
 const p=await browser.newPage({locale:"en-US",viewport:{width:1040,height:1020}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true])for(const custom of [false,true]){
  const id=tests.length;
  tests.push({dark,rtl,custom,id});
  await p.evaluate(windowCase=>window.show(windowCase),tests[id]);
  await p.locator(`[data-id="${id}"]`).waitFor({timeout:2500});
  const regions=await p.locator('.fui-Persona').evaluateAll(els=>els.map(el=>Array.from(el.children,c=>{
   const {x,y,width,height}=c.getBoundingClientRect();
   return [Array.from(c.classList).find(s=>s.startsWith("fui-Persona__")).slice(13),x,y,width,height];
  })));
  const heights=await p.locator('.fui-Persona').evaluateAll(els=>els.map(el=>el.getBoundingClientRect().height));
  if(!gray)fs.writeFileSync(path.join(dir,id+"-height.json"),JSON.stringify(heights));
  assert.equal(regions.length,20);
  assert(regions.every(r=>r.length===5));
  if(gray)assert.deepEqual(regions,JSON.parse(vmUtf8.read(path.join(dir,id+".json"))));
  else fs.writeFileSync(path.join(dir,id+".json"),JSON.stringify(regions));
  await p.screenshot({path:path.join(dir,(gray?"gray-":"")+id+".png")});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
