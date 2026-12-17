const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/dialog-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'dialog-v9.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const mode of ['modal','alert','non-modal'])for(const controlled of [false,true])for(const keep of [false,true]){
 const c={id:tests.length,mode,controlled,keep,steps:[]};
 const opts={...c,prevent:true,external:false};
 delete opts.steps;
 const p=await browser.newPage({viewport:{width:760,height:420},reducedMotion:'reduce'});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});await p.evaluate(o=>show(o),opts);
 const record=async key=>{
    if(Array.isArray(key))await p.mouse.click(...key);
    else if(typeof key==='object'){Object.assign(opts,key);await p.evaluate(o=>update(o),opts)}
    else await p.keyboard.press(key);
    await p.waitForTimeout(keep && !opts.prevent && (key==="Escape" || key.external===false) ? 650 : 100);
    const data=await p.evaluate(()=>{
        const surface=document.querySelector('.fui-DialogSurface');
        return {target:document.activeElement.tagName,visible:document.activeElement.checkVisibility({visibilityProperty:true}),mounted:!!surface,open:!!surface&&window.dialogOpen,events:events.join(''),focus:document.activeElement.tagName==='BUTTON'?document.activeElement.ariaLabel||document.activeElement.innerText:''};
    });
    c.steps.push({key,...data});
 };
 await record([64,32]);await record({prevent:false});await record([64,32]);
 if(controlled)await record({external:true});
 await record({prevent:true});await record('Escape');await record({prevent:false});await record('Tab');await record('Escape');
 if(controlled)await record({external:false});
 if(keep){
  await record('Enter');await record('Tab');await record([500,245]);await record([64,32]);
  if(controlled)await record({external:true});
 }
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
