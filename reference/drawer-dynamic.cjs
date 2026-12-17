const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/drawer-focus');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'drawer-focus.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const tests=[];
 for(const rtl of [false,true])for(const compact of [false,true])for(const change of ['absent','disabled'])for(const footerless of [true,false])for(const mode of ['modal','non-modal']){
  const c={id:tests.length,rtl,compact,footerless,mode,dynamic:true,change,steps:[]};
  const p=await browser.newPage({viewport:{width:540,height:440},reducedMotion:'reduce'});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  await p.evaluate(o=>show(o),c);
  const reach=mode==='modal'?Array(footerless?1:compact?2:3).fill('Shift+Tab'):Array(compact?1:2).fill('Tab');
  const sequence=['Tab','Enter',...reach,'enabled',change,'Tab','Shift+Tab',
    'enabled','Tab','Enter','Tab','Shift+Tab',change,'Tab','Shift+Tab','Enter','Escape'];
  for(const key of sequence){
    if(['enabled','disabled','absent'].includes(key))await p.evaluate(v=>updateTail(v),key);
    else await p.keyboard.press(key);
    await p.waitForTimeout(key==='Enter'||key==='Escape'?150:65);
    const step=await p.evaluate(key=>{
      const e=document.activeElement;
      return {key,focus:e.tagName==='BUTTON'?(e.ariaLabel||e.innerText):e.tagName,events:events.join(''),open:!!document.querySelector('.fui-OverlayDrawer')};
    },key);
    c.steps.push(step);
  }
  assert.equal(c.steps.at(-6).focus,'More');
  assert.equal(c.steps.at(-5).key,change);
  console.log(c.id,c.steps.at(-5).focus,c.steps.at(-5).open);
  tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'dynamic.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
