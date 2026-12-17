const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/drawer-nested');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'drawer-nested.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const tests=[];
 for(const rtl of [false,true])for(const alert of [false,true])for(const footer of [false,true]){
  const c={id:tests.length,rtl,alert,footer,steps:[]};
  const p=await browser.newPage({viewport:{width:760,height:440},reducedMotion:'reduce'});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),c);
  const sequence=['Tab','Enter','Tab','Enter','Shift+Tab','Tab','Tab','Enter','Escape','Enter','Enter','Enter','backdrop','Tab','Escape'];
  if(!alert)sequence.push('Enter','Tab','Enter','backdrop','Shift+Tab','Escape');
  else sequence.push('Escape');
  for(const key of sequence){
    if(key==='backdrop')await p.mouse.click(rtl?650:110,210);
    else await p.keyboard.press(key);
    await p.waitForTimeout(['Enter','Escape','backdrop'].includes(key)?200:65);
    const step=await p.evaluate(key=>{
      const e=document.activeElement;
      return {key,focus:e.tagName==='BUTTON'?(e.ariaLabel||e.innerText):'',events:events.join(''),depth:document.querySelectorAll('.fui-OverlayDrawer').length};
    },key);
    c.steps.push(step);
  }
  console.log(c.id,c.steps.map(s=>s.depth+'/'+s.focus).join(' '));
  tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
