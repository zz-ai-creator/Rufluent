const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const themed=process.argv.includes('--themes');
const dir=path.resolve(__dirname,'../.local/spin'+(themed?'-themes':''));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'spin.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const scheme of Array.from({length:themed?9:2},(_,i)=>i))for(const rtl of [false,true]){
 const c={id:tests.length,dark:scheme===1,scheme:themed?scheme:-1,rtl,steps:[]};
 const p=await browser.newPage({viewport:{width:704,height:448}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 c.boxes=await p.evaluate(o=>show(o),c);
 const snap=async name=>{if(themed&&name!=='base')return;await p.waitForTimeout(170);await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')})};
 const record=async key=>c.steps.push(await p.evaluate(key=>({key,log:events.join('/'),value:document.querySelector('input').value,values:[...document.querySelectorAll('input')].map(el=>el.value)}),key));
 await snap('base');
 for(const key of ['Tab','ArrowUp','PageUp','End','ArrowUp','ArrowDown','Home','ArrowDown','PageUp','PageDown','ArrowUp']){
   await p.keyboard.press(key);await record(key);
   if(c.steps.length===2)await snap('focus');
 }
 for(const i of [0,1,2,3,4,8,12,16]){
   const [,x,y,w,h]=c.boxes[i][2];
   await p.mouse.move(x+w/2,y+h/2);
   if(i===0)await snap('hover');
   await p.mouse.down();if(i===0)await snap('pressed');await p.mouse.up();
   await record('click'+i);
 }
 await p.mouse.move(1,1);await snap('final');
 await p.reload();await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 for(const key of ['Tab','3','Enter','Tab','4','Tab','2','Escape']){
    await p.keyboard.press(key);await record(key);
 }
 await snap("edited");
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
