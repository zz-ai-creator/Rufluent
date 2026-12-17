const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/popover-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'popover.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const tests=[];
 for(const controlled of [false,true])for(const outside of [true,false])for(const noFocus of [false,true])for(const dual of [false,true]){
  const cfg={controlled,external:false,mode:'click',probe:true,trap:true,outside,noFocus,dual};
  const p=await browser.newPage({viewport:{width:520,height:300},reducedMotion:'reduce'});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>{window.historyLog=[];show(o)},cfg);
  await p.waitForSelector('button');
  const steps=[];
  await p.evaluate(()=>{
    window.trace=[];
    document.addEventListener('focusin',e=>trace.push(e.target.outerHTML.slice(0,96)),true);
  });
  async function step(op){
    if(op==='open'||op==='close'){
      cfg.external=op==='open';
      await p.evaluate(o=>show(o),cfg);
    }else if(op.startsWith('focus:'))await p.getByText(op.slice(6),{exact:true}).evaluate(el=>el.focus());
    else await p.keyboard.press(op);
    await p.waitForTimeout(95);
    steps.push({op,trace:await p.evaluate(()=>trace.splice(0)),...await p.evaluate(()=>({open:document.querySelector('button').getAttribute('aria-expanded')==='true',events:window.historyLog,focus:document.activeElement.tagName==='BUTTON'?document.activeElement.innerText:''}))});
  }
  if(controlled){
    for(const op of ['Tab','Enter','open','focus:Action','Shift+Tab','Tab','Escape','close',
                     'focus:Details','Enter','open','focus:Action','focus:Next','close'])await step(op);
  }else{
    for(const op of ['Tab','Enter','Tab','Tab','Shift+Tab','Shift+Tab','Escape'])await step(op);
    if(steps.at(-1).open)await step('focus:Action');
    if(steps.at(-1).open)await step('Escape');
    for(const op of ['focus:Details','Enter','focus:Next'])await step(op);
    if(!steps.at(-1).open){await step('focus:Details');await step('Enter')}
    for(const op of ['focus:Action','focus:Details','focus:Next'])await step(op);
  }
  console.log(+outside,+noFocus,+dual,steps.map(s=>s.focus.slice(0,1)+(s.open?'+':'-')).join(' '),JSON.stringify(steps.at(-1).events));
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,'trap.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
