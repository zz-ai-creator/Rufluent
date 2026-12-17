const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tab-replace');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tab-replace.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];

 for(const controlled of [false,true])for(const auto of [false,true])for(const vertical of [false,true])for(const rtl of [false,true]){
   const c={controlled,auto,vertical,rtl,steps:[]};
   const p=await browser.newPage();
   await p.setContent('<div id="root"></div>');
   await p.addScriptTag({content:code});
   const forward=vertical?'ArrowDown':rtl?'ArrowLeft':'ArrowRight';
   const back=vertical?'ArrowUp':rtl?'ArrowRight':'ArrowLeft';
   const long='ABCEFGHIJKLMNOPQRSTUVWXD';
   const burst=[back,'Enter',forward,'Space','Home','Enter','End','Enter'];
   for(const op of [{order:'ABCD'},'Tab',
       'down:Space','down:Space','up:Space','down:Space',forward,'up:Space',
       'down:Enter','down:Enter','up:Enter',back,forward,{order:'XABCD'},{order:'CDAXB'},'Enter',
       {order:'DAXB'},{order:'DAXBC'},'Enter','Tab',{order:'DAXBC',disabled:'C'},'Enter',{order:'ABCEFGHIJKLMNOPQRSTUVWXD'},'Enter',
       {order:'ABCDEFGHIJKLMNOPQRSTUVWX'},'Enter',{order:'ABCEFGHIJKLMNOPQRSTUVWXD'},'Space',
       {order:'DABCEFGHIJKLMNOPQRSTUVWX'},{order:long,disabled:'X',burst:burst.length},...burst,
       {order:'ABCEFGHIJKLMNOPQRSTUVWXD',disabled:'D'},'Enter',{order:''}]){
     if(typeof op==='string'){
       const [method,key]=op.includes(':')?op.split(':'):['press',op];
       await p.keyboard[method](key);
     }
     else await p.evaluate(o=>show(o),{...c,...op,steps:undefined});
     await p.waitForTimeout(45);
     c.steps.push(await p.evaluate(op=>({op,focus:document.activeElement.getAttribute('role')==='tab'?document.activeElement.dataset.key:'',
        selected:document.querySelector('[role=tab][aria-selected=true]')?.dataset.key??'',events:window.events.join('')}),op));
   }
   tests.push(c);
   await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
