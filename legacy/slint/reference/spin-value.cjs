const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/spin-value');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'spin-value.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true]){
 const c={id:tests.length,dark,rtl,steps:[]};
 const p=await browser.newPage({viewport:{width:420,height:252}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 c.boxes=await p.evaluate(o=>show(o),c);
 const snap=async name=>{await p.waitForTimeout(170);await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')})};
 await snap('base');
 for(const key of ['Tab','ArrowUp','ArrowDown','ArrowDown','Tab','PageDown','Tab','3','p','x','Enter','Tab','ArrowUp','Tab','ArrowUp','ArrowUp','Tab','2','e','1','m','s','Enter','Tab','x','Enter','Tab','ArrowDown']){
   await p.keyboard.press(key);
   c.steps.push(await p.evaluate(key=>({key,log:events.join('/'),text:[...document.querySelectorAll('input')].map(n=>n.value).join('|')}),key));
 }
 await snap('final');
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
