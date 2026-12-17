const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/popover-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'popover.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const mode of ['click','context','hover'])for(const controlled of [false,true])for(const rtl of [false,true])for(const scroll of [false,true]){
  const cfg={mode,controlled,rtl,external:false,probe:true,delay:350,scroll,noFocus:mode==="click" && scroll!==rtl};
  const p=await browser.newPage({viewport:{width:520,height:300},reducedMotion:'reduce'});
  await p.setContent('<!doctype html><html dir="'+(rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>{window.historyLog=[];show(o)},cfg);
  await p.waitForSelector("button");
  const steps=[];
  async function step(op,ms=90){
   if(typeof op==='boolean'){cfg.external=op;await p.evaluate(o=>show(o),cfg)}
   else if(op==='scroll'){await p.mouse.move(12,12);await p.mouse.wheel(0,90)}
   else if(['Escape','Tab','Enter','Space','Shift+F10','ContextMenu'].includes(op))await p.keyboard.press(op);
   else if(op==='context'||op==='click')await p.mouse.click(240,48,{button:op==='context'?'right':'left'});
   else if(op==='outside')await p.mouse.click(12,12);
   else if(op==='enter')await p.mouse.move(240,48);
   else if(op==='leave')await p.mouse.move(12,12);
   else if(op==='panel')await p.locator('.fui-PopoverSurface button').hover();
   await p.waitForTimeout(ms);
   steps.push({op,ms,...await p.evaluate(()=>({open:document.querySelector('button').getAttribute('aria-expanded')==='true',events:window.historyLog,focus:document.activeElement.tagName==='BUTTON'?document.activeElement.innerText:''}))});
  }
  const open=async()=>{await step(mode==='hover'?'enter':mode);if(controlled)await step(true)};
  if(mode==='click'&&!controlled){
   await step('Tab');await step('Enter');await step('Escape');await step('Space');await step('Escape');
  }
  if(mode==='context'){
   await step('Tab');await step('Enter');await step('Space');
   for(const key of ['Shift+F10','ContextMenu']){
    await step(key);
    if(controlled)await step(true);
    await step('Escape');
    if(controlled)await step(false);
   }
   await step('click');
  }
  await open();
  if(mode==='hover'){await step('panel');await step('wait',420);await step('leave',440)}
  else {await step('Escape')}
  if(controlled)await step(false);
  await open();await step('scroll');await step('outside');
  if(controlled)await step(false);
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})();
