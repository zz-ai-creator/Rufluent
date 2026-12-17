const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true])for(const small of [false,true])for(const multiple of [false,true]){
 const c={id:tests.length,dark,rtl,small,multiple,steps:[]};
 const p=await browser.newPage({viewport:{width:300,height:480}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 const record=async (key,frame)=>{
 if(frame)await p.waitForTimeout(['tools','closed','again','view'].includes(frame)?350:150);
 if(frame)await p.evaluate(async()=>{
 await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
 await Promise.allSettled(document.getAnimations().filter(a=>a.effect.getTiming().iterations!==Infinity).map(a=>a.finished));
 });
 const state=await p.evaluate(()=>({
 focus:document.activeElement.tagName==='BODY'?'':document.activeElement.innerText,
 events:events.join(''),current:[...document.querySelectorAll('[aria-current=page]')].map(el=>el.innerText).join(''),
 open:[...document.querySelectorAll('[aria-expanded=true]')].map(el=>el.innerText).join(''),
 boxes:[...document.querySelectorAll('.fui-Nav button,.fui-NavSectionHeader,.fui-NavDivider')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.innerText||'Divider',x,y,width,height]})
 }));
 c.steps.push({key,frame,...state});
 if(frame)await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+frame+'.png')});
 };
 await record('','base');
 for(const [key,frame] of [['Tab'],['ArrowDown'],['Tab'],['Enter','saved'],['Tab'],['Space','tools'],['Tab'],['Enter','brush']]){
 await p.keyboard.press(key);await record(key,frame);
 }
 for(const [name,frame] of [['Tools','closed'],['Tools','again'],['View','view'],['Output','output'],['Home','home']]){
 const b=await p.getByText(name,{exact:true}).boundingBox();
 const pt=[b.x+b.width/2,b.y+b.height/2];
 await p.mouse.click(...pt);await p.mouse.move(1,1);await record(pt,frame);
 }
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
