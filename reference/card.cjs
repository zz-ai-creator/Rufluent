const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const themed=process.argv.includes('--themes');
const dir=path.resolve(__dirname,'../.local/card'+(themed?'-input':''));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'card.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const scheme of Array.from({length:themed?9:2},(_,i)=>i))for(const rtl of [false,true]){
 const c={id:tests.length,dark:scheme===1,scheme:themed?scheme:-1,rtl,steps:[]};
 const p=await browser.newPage({viewport:{width:960,height:600}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 c.boxes=await p.evaluate(o=>show(o),c);
 const snap=async name=>{if(themed)return;await p.waitForTimeout(170);await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')})};
 const record=async key=>c.steps.push(await p.evaluate(key=>({key,focus:document.activeElement.tagName,log:events.join('-'),selected:[...document.querySelectorAll('input')].map((el,i)=>el.checked?i:-1).filter(i=>i>=0)}),key));
 await snap('base');
 for(const key of ['Tab','Enter','Space','Tab','Enter','Tab','Space']){
   await p.keyboard.press(key);await record(key);
   if(c.steps.length===1)await snap('focus');
 }
 await snap('selected');
 for(const i of [0,2,3,7,8]){
   const [,x,y]=c.boxes[i][0];
   await p.mouse.move(x+40,y+40);
   if(i===0)await snap('hover');
   await p.mouse.down();if(i===0)await snap('pressed');await p.mouse.up();
   await record('click'+i);
 }
 await p.locator('.fui-CardFooter button').first().click();
 await record('footer');
 await p.mouse.move(1,1);await snap('clicked');
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
