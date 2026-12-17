const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toolbar-stack');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toolbar-radio.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({viewport:{width:480,height:240},reducedMotion:'no-preference'});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(let scheme=0;scheme<9;scheme++)for(const press of [false,true])for(const at of [25,50,75]){
  for(let attempt=0;attempt<3;attempt++){
  await p.mouse.move(1,1);
  await p.evaluate(c=>show(c),{scheme,size:'medium',id:tests.length*3+attempt});
  await p.waitForTimeout(120);
  await p.mouse.move(68,115);
  if(press){
   await p.waitForTimeout(125);
   await p.mouse.down();
  }
  const before=await p.evaluate(at=>{
   const b=document.querySelectorAll('button')[3];
   for(const a of b.getAnimations()){a.pause();a.currentTime=at}
   return [getComputedStyle(b).backgroundColor,getComputedStyle(b).color];
  },at);
  if(press)await p.mouse.up();else await p.mouse.move(1,1);
  const state=await p.evaluate(()=>{
   const b=document.querySelectorAll('button')[3],icon=b.querySelector('svg');
   const animations=b.getAnimations({subtree:true});
   const props=animations.map(a=>[a.transitionProperty,a.effect.getTiming().duration]);
   for(const a of animations)a.pause();
   const samples=Array.from({length:101},(_,ms)=>{
    for(const a of animations)a.currentTime=ms;
    const s=getComputedStyle(b);
    return {ms,fill:s.backgroundColor,ink:s.color,tint:getComputedStyle(icon).color};
   });
   for(const a of animations)a.finish();
   return {props,samples};
  });
  const first=state.samples[0];
  if(first.fill!==before[0]||first.ink!==before[1]){
   if(attempt===2)throw Error('Missed reversal start '+[scheme,press,at]);
   continue;
  }
  tests.push({scheme,press,at,before,...state});
  break;
  }
 }
 fs.writeFileSync(path.join(dir,'reverse.json'),JSON.stringify(tests,null,2),'utf8');
 }finally{await browser.close()}
})();
