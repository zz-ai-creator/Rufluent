const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav-uia');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const rtl of [false,true])for(const multiple of [false,true]){
   const page=await browser.newPage({viewport:{width:300,height:480}});
   await page.setContent('<body style="margin:0"><div id="root"></div>');
   await page.addScriptTag({content:code});
   await page.evaluate(o=>show(o),{rtl,multiple,small:false,dark:false});
   const nav=page.locator('.fui-Nav[aria-label="Workspace"]');
   assert.equal(await nav.count(),1);
   assert.equal(await nav.evaluate(el=>el.tagName),'DIV');
   const frames=[];
   for(const action of ['','Saved','Tools','Brush','Tools','Tools','View','Output','View','Help','Home']){
     if(action)await nav.getByRole('button',{name:action,exact:true}).click();
     await page.waitForTimeout(150);
     await page.evaluate(()=>Promise.allSettled(document.getAnimations().filter(a=>a.effect.getTiming().iterations!==Infinity).map(a=>a.finished)));
     const buttons=await nav.getByRole('button').evaluateAll(nodes=>nodes.map(n=>({
       name:n.textContent,current:n.getAttribute('aria-current')==='page',expanded:n.getAttribute('aria-expanded')
     })));
     assert.equal(buttons.filter(b=>b.current).length,1);
     assert.equal(buttons.filter(b=>b.expanded!==null).length,2);
     const events=await page.evaluate(()=>window.events.join(''));
     frames.push({action,buttons,events});
   }
   tests.push({rtl,multiple,frames});
   await page.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
