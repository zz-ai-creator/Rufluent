const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dpi=Number(process.argv[2]||100);
assert.ok([100,125,150,200].includes(dpi));
const dir=path.resolve(__dirname,'../.local/toolbar-pixels'+(dpi===100?'':'-'+dpi));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toolbar-pixels.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({deviceScaleFactor:dpi/100,viewport:{width:680,height:228},reducedMotion:'reduce'});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.addStyleTag({content:'*{transition:none!important;animation:none!important}'});
 for(let scheme=0;scheme<9;scheme++){
   await p.mouse.move(4,4);
   const boxes=await p.evaluate(s=>show(s),scheme);
   assert.equal(boxes.length,18);
   tests.push(boxes);
   const save=frame=>p.screenshot({path:path.join(dir,scheme+'-'+frame+'.png')});
   await save(0);
   let frame=0;
   for(let row=0;row<3;row++)for(const x of [170,270,400,490]){
     await p.mouse.move(x,46+64*row);
     await save(++frame);
     await p.mouse.down();await save(++frame);
     await p.mouse.move(4,4);await p.mouse.up();
   }
 }
 fs.writeFileSync(path.join(dir,'boxes.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
