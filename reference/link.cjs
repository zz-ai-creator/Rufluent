const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/link');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'link.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 for(const dark of [0,1]){
 const p=await browser.newPage({viewport:{width:720,height:288}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(v=>show(v),dark);
 const links=p.locator('.fui-Link');
 await links.last().waitFor({timeout:3000});
 const shot=state=>p.screenshot({path:path.join(dir,dark+"-"+state+".png")});
 const style=el=>el.evaluate(e=>{const c=getComputedStyle(e);return [c.color,c.textDecorationLine,c.textDecorationStyle]});
 const states=[];
 await shot("rest");
 for(const i of [0,1,2,4,5]){
   await p.keyboard.press("Tab");
   const el=links.nth(i);
   assert(await el.evaluate(e=>document.activeElement===e));
   await p.waitForTimeout(70);
   states.push([i,"tab",...await style(el)]);
   await shot("tab"+i);
   for(const k of ["Enter","Space"]){await p.keyboard.down(k);await p.keyboard.up(k)}
 }
 assert.deepEqual(await p.evaluate(()=>events),[0,0,1,2,2,5]);
 for(const i of [0,6,12,18,3,4]){
   const el=links.nth(i);
   await el.hover();
   states.push([i,"hover",...await style(el)]);
   await shot("hover"+i);
   await p.mouse.down();
   states.push([i,"down",...await style(el)]);
   await shot("down"+i);
   await p.mouse.up();
 }
 await links.nth(1).click();
 await links.nth(2).click();
 assert.deepEqual(await p.evaluate(()=>events),[0,0,1,2,2,5,0,6,12,18,1,2]);
 fs.writeFileSync(path.join(dir,dark+"-states.json"),JSON.stringify(states));
 await p.close();
 }
 }finally{await browser.close()}
})();
