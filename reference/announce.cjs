const {chromium}=require('playwright-core'),fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/announce');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'announce.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const groups=[
 [{message:'Save'},{message:'Save'},{message:'Offline',alert:true},{message:'Both',alert:true,polite:true},{message:'Low',alert:true,priority:0},{message:'High',polite:true,priority:2}],
 [{message:'1%',batchId:'a'},{message:'2%',batchId:'b',priority:1},{message:'3%',batchId:'a',priority:2},{message:'4%',batchId:'b'},{message:'5%',priority:3}],
 [{message:'Ready',priority:-1},{message:'完成',priority:1},{message:'完了',priority:2},{message:'저장',priority:5},{message:''}],
 [{message:'Again'}],[{message:'Again'}]
];
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const batch of [false,true]){
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.evaluate(batch=>{
    window.historyLog=[];
    Object.defineProperty(document,'ariaNotify',{value:batch?undefined:(message,{priority})=>historyLog.push([message,priority==='high'])});
  },batch);
  await page.addScriptTag({content:code});
  await page.waitForFunction(()=>window.send);
  if(batch)await page.evaluate(()=>{
   const el=document.querySelector('[aria-live="assertive"][data-tabster-never-hide]');
   window.region=el;
   new MutationObserver(()=>{if(el.firstElementChild)historyLog.push([el.textContent,el.getAttribute('aria-live')==='assertive'])}).observe(el,{childList:true});
  });
  for(const [i,g] of groups.entries()){
   await page.evaluate(items=>send(items),g);
   if(batch)await page.waitForFunction(i=>historyLog.length===i+1,i,{timeout:2000});
  }
  if(batch)await page.waitForFunction(()=>region.childNodes.length===0);
  const expected=await page.evaluate(()=>historyLog);
  assert.equal(expected.length,batch?groups.length:groups.flat().length);
  tests.push({batch,groups,expected});await page.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
