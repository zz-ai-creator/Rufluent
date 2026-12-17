const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/dialog-v9');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'dialog-v9.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true])for(const mode of ['modal','alert','non-modal'])for(const start of [false,true]){
 const c={id:tests.length,dark,rtl,mode,start,steps:[]};
 const p=await browser.newPage({viewport:{width:760,height:420}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 const record=async(key,frame)=>{
 if(frame || key==='Escape'||key==='Enter'||Array.isArray(key)){
 await p.waitForTimeout(65);
 await p.evaluate(async()=>{await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));await Promise.allSettled(document.getAnimations().map(a=>a.finished))});
 }
 await p.waitForTimeout(95); const data=await p.evaluate(()=>({
 focus:document.activeElement.tagName==='BUTTON'?document.activeElement.ariaLabel||document.activeElement.innerText:'',
 events:events.join(''),open:!!document.querySelector('.fui-DialogSurface'),
 boxes:[...document.querySelectorAll('button,h2,[data-text],.fui-DialogSurface')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.matches('.fui-DialogSurface')?'Surface':el.ariaLabel||el.innerText||'Dismiss',x,y,width,height]})
 }));
 c.steps.push({frame,key,...data});
 if(frame)await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+frame+'.png')});
 };
 const press=async(k,f)=>{await p.keyboard.press(k);await record(k,f)};
 const click=async(pt,f)=>{await p.mouse.click(...pt);await p.mouse.move(1,1);await record(pt,f)};
 await click([64,32],'base');
 await press('Tab','focus');
 if(mode!=='non-modal'){await press('Tab');await press('Shift+Tab')}
 await press('Escape','closed');
 await click([64,32]);
 await click([30,360],'outside');
 if(!c.steps.at(-1).open)await click([64,32]);
 const b=c.steps.at(-1).boxes.find(r=>r[0]==='Save');
 await click([b[1]+48,b[2]+16],'saved');
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
