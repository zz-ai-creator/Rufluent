const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/drawer-nested');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'drawer-nested.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const tests=[];
 for(const rtl of [false,true])for(const alert of [false,true]){
  const p=await browser.newPage({viewport:{width:760,height:440},reducedMotion:'no-preference'});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  for(const exit of [false,true])for(const target of ['Details','Inspect'])for(const ms of [65,180]){
   const id=tests.length;
   await p.evaluate(o=>show(o),{rtl,alert,footer:true,id});
   for(const [i,key] of ['Tab','Enter','Tab','Enter'].entries()){
     await p.keyboard.press(key);
     await p.waitForTimeout(key==='Enter'&&(exit||i===1)?350:35);
   }
   if(exit)await p.keyboard.press('Escape');
   await p.waitForFunction(()=>document.getAnimations().some(a=>a.playState==='running'&&a.effect.target.classList.contains('fui-OverlayDrawer')&&a.effect.target.innerText.includes('Inspect')),null,{timeout:1500});
   const tracks=await p.evaluate(t=>document.getAnimations().filter(a=>a.playState==='running'&&a.effect.getTiming().duration===250).map(a=>{
     a.pause();a.currentTime=t;
     return [a.effect.target.className.split(' ')[0],a.effect.getTiming().duration];
   }),ms);
   assert.equal(tracks.length,2);
   assert(tracks.some(([name,d])=>name==='fui-OverlayDrawer'&&d===250));
   const focus=await p.evaluate(()=>document.activeElement.ariaLabel||document.activeElement.innerText);
   assert.equal(focus,'Close Inner');
   const panelX=await p.getByText('Inspect',{exact:true}).evaluate(el=>el.closest('.fui-OverlayDrawer').getBoundingClientRect().x);
   const pos=await p.getByText(target,{exact:true}).evaluate(el=>{
     const {x,y,width,height}=el.getBoundingClientRect();
     return [Math.round(x+width/2),Math.round(y+height/2)];
   });
   const hit=await p.evaluate(([x,y])=>document.elementFromPoint(x,y)?.className.split(' ')[0],pos);
   assert(pos[0]>0&&pos[0]<760);
   assert.equal(hit==='fui-Button',target==='Inspect');
   await p.mouse.click(...pos);
   await p.waitForTimeout(80);
   const events=await p.evaluate(()=>window.events.join(''));
   console.log(id,exit,target,ms,pos,hit,events);
   assert(events.startsWith('OuterOpenInnerOpen'));
   let after=null;
   if(exit){
     await p.evaluate(()=>document.getAnimations().filter(a=>a.playState==='paused').forEach(a=>a.finish()));
     await p.waitForFunction(()=>document.querySelectorAll('.fui-OverlayDrawer').length===1,null,{timeout:1500});
     const trigger=await p.getByText('Details',{exact:true}).boundingBox();
     const point=[trigger.x+trigger.width/2,trigger.y+trigger.height/2];
     await p.mouse.click(...point);
     await p.waitForTimeout(65);
     after={point,events:await p.evaluate(()=>window.events.join(''))};
     assert.equal(after.events,events+'InnerOpen');
   }
   tests.push({id,rtl,alert,exit,target,ms,pos,panelX,focus,hit,events,tracks,after});
   await p.evaluate(()=>{document.activeElement.blur();});
  }
  await p.close();
 }
 fs.writeFileSync(path.join(dir,'hits.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
