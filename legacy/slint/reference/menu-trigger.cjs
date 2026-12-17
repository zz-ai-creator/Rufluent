const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu-trigger');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'menu-trigger.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const mode of ['plain','arrow','context','disabled','hover','persistent','context-key','context-key-arrow']){
  const id=tests.length,context=mode.startsWith('context'),disabled=mode==='disabled',cfg={id,persist:mode==="persistent",hover:mode==="hover",context,disabled,arrow:mode.endsWith('arrow'),dark:id%2===1};
  const p=await browser.newPage({viewport:{width:320,height:280}});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector("button");
  const steps=[];
  const run=async key=>{
   const target=['click','right'].includes(key)?[74,46]:key==='outside'?[300,250]:key==='away'?[2,2]:key==='hover'?[74,46]:['item','pick'].includes(key)?[74,85]:null;
   if(['hover','away','item'].includes(key))await p.mouse.move(...target);
   else if(target)await p.mouse.click(...target,{button:key==='right'?'right':'left'});
   else if(key!=='base')await p.keyboard.press(key);
   await p.waitForTimeout(cfg.hover?950:420);
   const data=await p.evaluate(()=>{
    const items=Array.from(document.querySelectorAll('[role=menuitem]'));
    const trigger=document.querySelector('button'),panel=document.querySelector('.fui-MenuPopover');
    const boxes=Array.from(document.querySelectorAll('button,.fui-MenuPopover,[role=menuitem]'),el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [el.classList[0],x,y,width,height]});
    return {boxes,open:!!panel,active:items.indexOf(document.activeElement),focus:document.activeElement===trigger?'trigger':document.activeElement.textContent==='Next'?'next':'other',events:events.join('-')};
   });
   await p.screenshot({path:path.join(dir,id+'-'+steps.length+'.png')});
   steps.push({...data,key,target});
  };
  for(const key of (mode.startsWith('context-key')?['base','Tab','Shift+F10','ArrowDown','Enter','ContextMenu','End','Escape','away']:cfg.persist?['base','Tab','ArrowDown','Enter','Space','ArrowDown','ArrowRight','Enter','click','pick','away','Escape']:cfg.hover?['base','hover','item','away','hover','Escape','away']:disabled?['base','click','away','right','away','Tab']:context?
   ['base','Tab','ArrowDown','Enter','Space','click','right','away','ArrowDown','Enter','right','away','Escape']:
   ['base','Tab','ArrowUp','ArrowDown','ArrowDown','ArrowRight','Enter','Space','End','Enter','Enter','Escape','click','away','ArrowDown','Escape','click','away','outside','click','away','click','away']))await run(key);
  console.log(id,steps.map(s=>s.key+':'+(s.open?s.active:s.focus)).join(' '),steps.at(-1).events);
  tests.push({...cfg,steps});await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
