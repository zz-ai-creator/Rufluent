const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tag-mixed');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tag-mixed.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 for(const rtl of [false,true])for(const selectable of [false,true]){
 const page=await browser.newPage();
 await page.setContent('<div id="root"></div>');
 await page.addScriptTag({content:code});
 await page.evaluate(options=>show(options),{deferred:true,selectable,rtl});
 await page.waitForSelector('[data-part=b]');
 const session=await page.context().newCDPSession(page);
 const frames=[];
 for(const action of selectable?['','c','e','f','c']:['']){
   if(action)await page.locator('[data-part='+action+']').click();
   if(action)await page.waitForFunction(({action,previous})=>
     document.querySelector('[data-part='+action+']').getAttribute('aria-pressed')===String(!previous),
     {action,previous:frames.at(-1).result.find(r=>r.name===action).pressed},{timeout:2000});
   const {nodes}=await session.send('Accessibility.getFullAXTree');
   const byId=new Map(nodes.map(n=>[n.nodeId,n]));
   const result=[];
   function visit(n){
     if(['toolbar','button'].includes(n.role.value)){
       const pressed=n.properties.find(p=>p.name==='pressed')?.value.value;
       result.push({role:n.role.value,name:n.name.value,
         disabled:n.properties.some(p=>p.name==='disabled'&&p.value.value),
         pressed:pressed==null?null:String(pressed)==='true'});
     }
     for(const id of n.childIds||[])visit(byId.get(id));
   }
   visit(nodes.find(n=>n.role.value==='toolbar'));
   assert.equal(result.length,9);
   assert.equal(result.filter(r=>r.pressed!==null).length,selectable?3:0);
   const dom=await page.locator('[aria-pressed]').evaluateAll(ns=>ns.map(n=>n.getAttribute('aria-pressed')==='true'));
   assert.deepEqual(result.filter(r=>r.pressed!==null).map(r=>r.pressed),dom);
   frames.push({action,result});
 }
 fs.writeFileSync(path.join(dir,(selectable?'selectable':'plain')+(rtl?'-rtl':'')+'.json'),JSON.stringify(frames));
 await page.close();
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
