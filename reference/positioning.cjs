const {chromium}=require('playwright-core'),fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/positioning');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'positioning.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const page=await browser.newPage({viewport:{width:520,height:340}});
 await page.setContent('<!doctype html><style>body{margin:0;overflow:hidden}.panel{width:144px}</style><div id="root"></div>');
 await page.addScriptTag({content:code});
 const cases=[];
 for(const reverse of [false,true])for(let side=0;side<4;side++)for(let alignment=0;alignment<5;alignment++){
  for(const spec of [{},{cover:true},{match:true},{delta:13,gap:12},{ax:4,ay:4,pad:8},{ax:420,ay:304,pad:12},{ax:420,ay:4},{ax:4,ay:304},{ax:4,ay:4,pinned:true},{ax:420,ay:304,pinned:true,pad:5},{ax:44,ay:35,gap:-4,delta:-12}]){
   cases.push({id:cases.length,reverse,side,alignment,ax:212,ay:154,gap:8,delta:0,pad:0,pinned:false,cover:false,match:false,...spec});
  }
 }
 await page.evaluate(c=>show(c),cases);
 await page.waitForFunction(n=>Array.from(document.querySelectorAll('.panel')).filter(el=>el.style.transform||el.style.left).length===n,cases.length,{timeout:5000});
 const boxes=await page.evaluate(()=>Array.from(document.querySelectorAll('.panel'),el=>{
  const r=el.getBoundingClientRect();return [r.x,r.y,r.width];
 }));
 assert.equal(boxes.length,cases.length);assert.deepEqual(boxes[0],[188,194,144]);
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(cases.map((c,i)=>({...c,expected:boxes[i]}))));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
