const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/toolbar');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toolbar-values.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const cases=[];
 for(const rtl of [false,true])for(const controlled of [false,true])for(const padding of [0,40,72]){
   const p=await browser.newPage({viewport:{width:8000,height:120}});
   await p.setContent('<div id="root"></div>');
   await p.addScriptTag({content:code});
   await p.evaluate(c=>show(c),{rtl,controlled,padding});
   await p.waitForSelector('[role=toolbar]');
   const steps=[];
   for(const v of 'babacclrrlaab'){
     await p.getByRole(['l','r'].includes(v)?'radio':'button',{name:v,exact:true}).click({timeout:2000});
     const state=await p.evaluate(()=>({changes:window.changes,checked:[...document.querySelectorAll('[aria-pressed=true],[aria-checked=true]')].map(e=>e.textContent).join('')}));
     steps.push({v,...state});
   }
   cases.push({rtl,controlled,padding,steps});
   await p.close();
 }
 fs.writeFileSync(path.join(dir,'values.json'),JSON.stringify(cases));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
