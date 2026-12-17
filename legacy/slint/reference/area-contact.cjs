const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'color-area.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];

 for(const [width,height] of [[320,300],[200,200],[301,319],[400,400],[300,300]])
 for(const rtl of [false,true])for(const button of width===320?['left','right','middle','touch']:['left']){
 const c={rtl,button,width,height,square:width===300,steps:[]};
 const p=await browser.newPage({viewport:{width:500,height:560},hasTouch:true});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 const area=p.locator('.fui-ColorArea');
 assert.deepEqual(await area.boundingBox(),{x:rtl?40+Math.min(0,width-300):40,y:40,width:Math.max(300,width),height:Math.max(300,height)});
 const session=await p.context().newCDPSession(p);
 async function step(key,x,y){
   if(button==='touch'){
     await session.send('Input.dispatchTouchEvent',{type:'touch'+key,touchPoints:['End','Cancel'].includes(key)?[]:[{x,y,id:1}]});
   }else if(key==='Move')await p.mouse.move(x,y);
   else if(key==='Start')await p.mouse.down({button});
   else await p.mouse.up({button});
   if(button==='touch' && ['Start','Move'].includes(key))
     await p.waitForFunction(n=>window.count>n,c.steps.at(-1)?.events??0,{timeout:1500});
   const state=await area.evaluate(el=>({events:window.count,model:['h','s','v','a'].map(k=>window.current[k]),focus:el.contains(document.activeElement)}));
   c.steps.push({key,x,y,...state});
 }
 if(width!==320){
   await step('Move',40,40);
   await step('Start',40,40);
   await step('End',40,40);
   await step('Move',50,50);
   await step('Start',50,50);
   for(let i=1;i<=width;i++)await step('Move',40+i,40+Math.round(i*height/width));
   await step('End',40+width,40+height);
 }else for(const end of ['End',button==='touch'?'Cancel':'End']){
   if(button!=='touch')await step('Move',80,70);
   await step('Start',80,70);
   await step('Move',205,168);
   await step('Move',385,20);
   await step('Move',16,345);
   await step('Move',270,205);
   await step(end,270,205);
   if(button!=='touch')await step('Move',104,89);
 }
 if(width!==320){
   assert.equal(c.steps[1].events,Number(c.square || (rtl && width<300)));
   assert.equal(c.steps.at(-1).events,c.steps[1].events+1+width);
 }
 tests.push(c);
 await p.close();
 }
 for(const rtl of [false,true]){
   const p=await browser.newPage({viewport:{width:400,height:440}});
   await p.setContent('<body style="margin:0"><div id="root"></div>');
   await p.addScriptTag({content:code});
   const c={rtl,button:'keyboard',steps:[]};
   await p.evaluate(o=>show(o),c);
   for(const key of ['Tab','Home','Home','ArrowLeft','PageUp','ArrowUp','PageDown','Tab',
     'End','End','ArrowUp','PageDown','ArrowLeft','Home','Shift+Tab','PageUp','End',
     'ArrowRight','ArrowDown','Tab','PageUp','ArrowDown','Tab','Shift+Tab','PageDown']){
     await p.keyboard.press(key);
     c.steps.push(await p.evaluate(key=>({key,events:window.count,model:['h','s','v','a'].map(k=>window.current[k]),
       focus:!!document.activeElement.closest('.fui-ColorArea'),label:document.activeElement.ariaLabel}),key));
   }
   tests.push(c);
   await p.close();
 }
 fs.writeFileSync(path.resolve(__dirname,'../.local/area-contact.json'),JSON.stringify(tests));
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
