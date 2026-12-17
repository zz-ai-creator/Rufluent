const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dynamic=process.argv.includes('--dynamic');
const states=process.argv.includes('--states');
const nested=process.argv.includes('--nested');
const dir=path.resolve(__dirname,dynamic?'../.local/nav-split-dynamic':states?'../.local/nav-split-states':nested?'../.local/nav-nested':'../.local/nav-split');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-split.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const [id,slots] of (dynamic?Array(8).fill('amt'):states?Array(14).fill('amt'):nested?Array(4).fill('amt'):['amt','amt','amt','amt','a','m','t','t']).entries()){
  const cfg={id,slots,nested,dark:!!(id&1),small:nested?!!(id&1):!!(id&2),rtl:[2,3,5,6].includes(id)};
  if(dynamic)Object.assign(cfg,{mode:8+Math.floor(id/2),rtl:!!(id%2)});
  if(states)Object.assign(cfg,{mode:1+Math.floor(id/2),rtl:!!(id%2)});
  const p=await browser.newPage({viewport:{width:340,height:130}});
  await p.setContent('<!doctype html><html dir="'+(cfg.rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('.fui-SplitNavItem');
  const steps=[];
  async function step(key,target){
   if(key==='click')await p.mouse.click(...target);
   else if(target)await p.mouse.move(...target);
   else if(key!=='base')await p.keyboard.press(key);
   await p.waitForTimeout(nested?550:250);
   const data=await p.evaluate(()=>{
    const buttons=[...document.querySelectorAll('.fui-SplitNavItem button')];
    const boxes=[document.querySelector('.fui-SplitNavItem'),...buttons].map(el=>{
     const {x,y,width,height}=el.getBoundingClientRect();return [x,y,width,height]});
    const tip=document.querySelector('[role=tooltip]');
    const rect=tip?.getBoundingClientRect();
    return {boxes,tip:rect?[rect.x,rect.y,rect.width,rect.height]:null,focus:buttons.indexOf(document.activeElement),events:events.join('-'),checked:!!document.querySelector('[aria-pressed=true]')};
   });
   await p.screenshot({path:path.join(dir,id+'-'+steps.length+'.png')});
   steps.push({...data,key,target});
  }
  await step('base');
  console.log(id,JSON.stringify(steps[0].boxes));
  const mid=([x,y,w,h])=>[Math.round(x+w/2),Math.round(y+h/2)];
  const buttons=steps[0].boxes.slice(1);
  if(dynamic){
   const slot=Math.min(cfg.mode-7,3);
   const update=()=>step('click',[50,110]);
   for(let i=0;i<=slot;i++)await step('Tab');
   await step('Space');
   await update();
   if(cfg.mode===11){
    await step('Space');await update();await step('Space');await update();
   }else{
    await step('Space');
    await step('click',mid(buttons[0]));
    for(let i=0;i<slot;i++)await step('Tab');
    await step('Shift+Tab');
    await update();await step('Tab');await step('Space');
   }
   await step('hover',mid(buttons[slot]));
  }else{
  if(nested)await step('Tab');
  await step('Tab');await step('Enter');
  const enabled=buttons.slice(1).map((_,i)=>i+1).filter(i=>cfg.mode!==7&&cfg.mode!==i+3);
  for(const i of enabled){await step('Tab');await step('Space')}
  if(cfg.mode>=4){
   await step('Tab');
   await step('Shift+Tab');
   for(const i of enabled)await step('Shift+Tab');
  }
  if(nested)await step('Escape');
  await step('hover',mid(buttons[0]));
  for(const box of buttons.slice(1))await step('click',mid(box));
  await step('away',[2,2]);await step('click',mid(buttons[0]));
  }
  tests.push({...cfg,steps});console.log(steps.map(s=>s.focus).join(','),steps.at(-1).events);
  fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));await p.close();
 }
 }finally{await browser.close()}
})();
