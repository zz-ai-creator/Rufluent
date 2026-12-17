const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toolbar-themes');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toolbar-appearance.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({reducedMotion:'reduce'});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.addStyleTag({content:'*{transition:none!important;animation:none!important}'});
 const read=()=>p.evaluate(()=>{
   const b=document.querySelector('button'),style=getComputedStyle(b);
   return [style.backgroundColor,style.color,getComputedStyle(b.querySelector('svg')).color];
 });
 for(let scheme=0;scheme<9;scheme++)for(const appearance of ['subtle','primary','transparent'])
 for(let kind=0;kind<3;kind++)for(const checked of kind?[false,true]:[false])for(const disabled of [false,true]){
   const config={scheme,appearance,kind,checked,disabled};
   await p.mouse.move(800,450);
   await p.evaluate(o=>show(o),config);
   const states=[await read()];
   if(!disabled){
     const box=await p.locator('button').boundingBox();
     await p.mouse.move(box.x+12,box.y+12);
     states.push(await read());
     await p.mouse.down();states.push(await read());await p.mouse.up();
   }
   tests.push({...config,states});
 }
 fs.writeFileSync(path.join(dir,'appearance.json'),JSON.stringify(tests));
 console.log(tests.length,'React toolbar appearances');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
