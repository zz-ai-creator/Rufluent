const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav-edge');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-edge.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let id=0;id<4;id++){
  const cfg={id,rtl:id>=2,dark:!!(id&1),end:!!(id&1),small:id===1||id===2};
  const p=await browser.newPage({viewport:{width:480,height:220}});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('.fui-SplitNavItem');
  const steps=[];
  const step=async(key,target)=>{
   if(key==='bottom'){
    await p.mouse.move(1,1);
    await p.evaluate(()=>{const el=document.querySelector('.fui-NavDrawerBody');el.scrollTop=el.scrollHeight});
   }else if(key==='hover'){
    await p.mouse.move(target[0]+(cfg.rtl?80:-80),target[1]);
    await p.waitForTimeout(200);
    await p.mouse.move(...target);
   }else if(target)await p.mouse.move(...target);
   await p.waitForTimeout(550);
   const data=await p.evaluate(()=>{
    const box=e=>{const {x,y,width,height}=e.getBoundingClientRect();return [x,y,width,height]};
    const tip=document.querySelector('[role=tooltip]');
    const buttons=[...document.querySelectorAll('.fui-SplitNavItem__toggleButton')];
    return {first:box(buttons[0]),last:box(buttons.at(-1)),tip:tip?box(tip):null,label:tip?.textContent||'',body:box(document.querySelector('.fui-NavDrawerBody'))};
   });
   console.log(id,key,JSON.stringify(data));
   await p.screenshot({path:path.join(dir,id+'-'+steps.length+'.png')});
   steps.push({...data,key,target});
  };
  const mid=([x,y,w,h])=>[Math.round(x+w/2),Math.round(y+h/2)];
  await step('base');await step('hover',mid(steps[0].first));await step('away',[1,1]);
  await step('bottom');await step('hover',mid(steps.at(-1).last));await step('away',[1,1]);
  tests.push({...cfg,steps});fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));await p.close();
 }
 }finally{await browser.close()}
})();
