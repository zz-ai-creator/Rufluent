const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const themed=process.argv.includes('--themes');
const dir=path.resolve(__dirname,'../.local/dialog-fit'+(themed?'-themes':''));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'dialog-fit.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const scheme of Array.from({length:themed?9:2},(_,i)=>i))for(const rtl of [false,true])for(const [width,height,long,start,mode] of themed?[[360,440,false,false],[720,440,false,true],[720,440,false,false,"non-modal"]]:[[360,440,false,false],[480,360,false,true],[481,359,false,false],[680,300,false,true],[400,420,true,false],[680,360,true,true],[400,300,true,false],[680,280,true,true]]){
 const c={id:tests.length,scheme:themed?scheme:-1,dark:scheme===1,rtl,width,height,long,start,mode:mode||'modal',steps:[]};
 const p=await browser.newPage({viewport:{width,height}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 await p.mouse.click(64,32);await p.mouse.move(1,1);
 await p.waitForTimeout(300);
 const record=async frame=>{
 await p.waitForTimeout(55);
 const data=await p.evaluate(()=>({
 focus:document.activeElement.innerText,
 boxes:[...document.querySelectorAll('h2,.fui-DialogSurface,.fui-DialogContent,.fui-DialogSurface button,[data-text]')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.classList.contains('fui-DialogSurface')?'Surface':el.classList.contains('fui-DialogContent')?'Content':el.hasAttribute('data-text')?'Text':el.innerText,x,y,width,height,el.scrollTop,el.scrollHeight,el.clientHeight]})
 }));
 c.steps.push({...data,frame});
 await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+frame+'.png')});
 };
 await record('base');
 if(long){
 await p.keyboard.press('Home');await p.waitForTimeout(240);await record('home');
 await p.keyboard.press('End');await p.waitForTimeout(240);await record('end');
 }
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
