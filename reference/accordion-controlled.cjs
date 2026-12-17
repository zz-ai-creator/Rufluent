const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/accordion');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'accordion.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const multiple of [false,true])for(const collapsible of [false,true]){
 const c={controlled:true,linear:true,multiple,collapsible,steps:[]};
 const p=await browser.newPage({viewport:{width:400,height:320}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');await p.addScriptTag({content:code});await p.evaluate(o=>show(o),c);await p.waitForTimeout(360);
 for(const key of ['Tab','ArrowUp','Enter','ArrowDown','Space','Space','End','ArrowDown','Enter','Home']){
  await p.keyboard.press(key);
  const state=await p.evaluate(()=>({focus:document.activeElement.textContent,requests:events.map(event=>event[0]+(event.slice(1).includes(event[0])?'+':'-')).join(''),open:[...document.querySelectorAll('button')].map((e,i)=>e.ariaExpanded==='true'?'abcd'[i]:'').join('')}));
  assert.equal(state.open,'a');c.steps.push({key,...state});
 }
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'controlled.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
