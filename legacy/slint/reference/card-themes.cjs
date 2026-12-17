const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/card-themes');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'card.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true]){
 const c={id:tests.length,scheme,rtl};
 const p=await browser.newPage({viewport:{width:960,height:600}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 c.boxes=await p.evaluate(o=>show(o),c);
 await p.screenshot({path:path.join(dir,c.id+'.png')});
 assert.equal(c.boxes.length,12);
 tests.push(c);
 await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
