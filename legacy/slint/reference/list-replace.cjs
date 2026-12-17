const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/list-actions');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'list-actions.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];

 for(const mode of ['none','single','multiselect'])for(const action of [false,true,"remove","disable"]){
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  const cfg={mode,composite:true};
  await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('[data-id]');
  const steps=[];
  const mutations=[{buttons:[1,2,0]},'Enter',{buttons:[2,0],order:[0,2,4]},'Enter',
    action==='disable'?{buttons:[2,0],disabled:0,order:[0,2,4]}:{buttons:[2],order:[0,2,4]},'Enter'];
  for(const op of typeof action==='string'?['Tab','ArrowDown','ArrowDown','ArrowRight',...mutations]:['Tab','ArrowDown','ArrowDown',...(action?['ArrowRight']:[]),[0,2,3,4],...(action?['Enter']:[]),[4,3,2,0],...(action?['Enter']:[]),[4,3,0],[4,3],[4],[]]){
   if(typeof op==='string')await p.keyboard.press(op);
   else await p.evaluate(o=>show(o),{...cfg,...(Array.isArray(op)?{order:op}:op)});
   await p.waitForTimeout(110);
   steps.push(await p.evaluate(op=>({op,ring:document.activeElement.matches('button:focus-visible'),clicked:window.events.join(''),focus:document.activeElement.closest('[data-id]')?.dataset.id??'-',button:document.activeElement.ariaLabel??'',selected:[...document.querySelectorAll('[data-id][aria-selected=true]')].map(e=>e.dataset.id)}),op));
  }
  tests.push({mode,action,steps});
  await p.close();
 }
 fs.writeFileSync(path.join(dir,'replace.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
