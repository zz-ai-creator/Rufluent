const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/toolbar');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toolbar-update.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 for(const rtl of [false,true])for(const vertical of [false,true]){
 const id=(vertical?'column':'row')+(rtl?'-rtl':'');
 const p=await browser.newPage({viewport:vertical?{width:160,height:400}:{width:400,height:100}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),{id,rtl,vertical,size:'medium'});
 await p.waitForSelector('[data-id=a]');
 const next=vertical?'ArrowDown':rtl?'ArrowLeft':'ArrowRight';
 const steps=[];
 for(const op of ['Tab',next,'=xab-dce','Enter','=xb-dcea','Enter',next,'=x-bdcef','Enter',next,next,'Enter','=ab-dce','Tab','Home',next,'=a-dce','Tab','Enter','End','Enter',
    '=d-','Tab','=da','Tab','Enter','=0123456789a','Enter','Home','End','Enter',
    'down','=x0123456789a','up','down','=xa','up','down','=xab','up',
    'down',next,'up','down','=xabc','up','down','=xac','up','Tab','Enter']){
   if(op.startsWith('='))await p.evaluate(order=>update(order),op.slice(1));
   else if(op==='down'||op==='up')await p.keyboard[op]('Space');
   else await p.keyboard.press(op);
   await p.waitForTimeout(85);
   steps.push(await p.evaluate(op=>({op,focus:document.activeElement.dataset.id??'',log:window.log}),op));
 }
 console.log(id,steps.map(s=>s.focus||'_').join(''),steps.at(-1).log);
 fs.writeFileSync(path.join(dir,'update-'+id+'.json'),JSON.stringify({rtl,vertical,steps}));
 await p.close();
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
