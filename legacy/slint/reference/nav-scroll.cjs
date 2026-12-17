const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav-edge');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-edge.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const tests=[];
 for(let id=0;id<12;id++){
  const mode=["split","plain","nested"][Math.floor(id/4)], variant=id%4;
  const cfg={id,mode,rtl:variant>=2,dark:!!(id&1),end:!!(id&1),small:variant===1||variant===2};
  const p=await browser.newPage({viewport:{width:480,height:220}});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('.fui-NavDrawerBody button');
  const steps=[];
  await p.waitForTimeout(300);
  for(const key of ['Tab','Tab',...Array(12).fill('ArrowDown'),'End','Home','ArrowUp',...Array(11).fill('ArrowUp')]){
    await p.keyboard.press(key);
    await p.waitForTimeout(60);
    steps.push(await p.evaluate(key=>{
      const body=document.querySelector('.fui-NavDrawerBody'),el=document.activeElement;
      const split=body.querySelector('.fui-SplitNavItem');
      const links=[...body.querySelectorAll(split?'.fui-SplitNavItem':'button')];
      if(links.length!==12)throw Error(body.innerText+' rows '+links.length);
      const index=links.findIndex(row=>row.contains(el))+1;
      return {key,index,pin:el.getAttribute("aria-label")==="Pin",offset:body.scrollTop,y:el.getBoundingClientRect().top-body.getBoundingClientRect().top,
       h:el.getBoundingClientRect().height,viewport:body.clientHeight,total:body.scrollHeight};
    },key));
  }
  assert.equal(new Set(steps.map(s=>s.index)).size,13);
  assert.equal(steps.some(s=>s.pin),mode==='split');
  console.log(id,mode,steps.length);
  tests.push({...cfg,steps});
  await p.close();
 }
 fs.writeFileSync(path.join(dir,'scroll.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
