const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const name=process.argv[2],plain=name==='tags';
const dir=path.resolve(__dirname,'../.local/'+name+'-themes');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,name+'.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const rtl of [false,true]){
 const p=await browser.newPage({viewport:plain?{width:960,height:504}:{width:1120,height:432}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 p.setDefaultTimeout(2500);
 for(let scheme=0;scheme<9;scheme++)for(const circular of [false,true]){
  const id=tests.length;
  tests.push({id,scheme,rtl,circular});
  await p.evaluate(o=>show(o),tests[id]);
  await p.locator(`[data-id="${id}"]`).waitFor();
  const rects=await p.locator(plain?".fui-Tag":".fui-InteractionTagPrimary,.fui-InteractionTagSecondary").evaluateAll(els=>els.map(el=>{
   const {x,y,width,height}=el.getBoundingClientRect();
   return [x,y,width,height,el.classList[0]];
  }));
  assert.equal(rects.length,plain?76:135);
  fs.writeFileSync(path.join(dir,id+".json"),JSON.stringify(rects));
  await p.screenshot({path:path.join(dir,id+".png")});
 }
 await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
