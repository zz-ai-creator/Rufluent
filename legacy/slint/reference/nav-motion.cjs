const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/nav-motion');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const small of [false,true])for(const rtl of [false,true]){
  const page=await browser.newPage({viewport:{width:300,height:480}});
  await page.setContent('<body style="margin:0"><div id="root"></div>');
  await page.addScriptTag({content:code});
  await page.evaluate(o=>show(o),{multiple:true,small,rtl});
  for(const open of [true,false]){
   await page.waitForTimeout(300);
   const data=await page.evaluate(async()=>{
    const button=document.querySelectorAll('.fui-Nav button')[2];
    button.click();
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
    const group=document.querySelector('.fui-NavSubItemGroup'),icon=button.querySelector('.fui-NavCategoryItem__expandIcon');
    const list=document.getAnimations().filter(a=>[group,icon].includes(a.effect.target));
    for(const a of list)a.pause();
    await Promise.all(list.map(a=>a.ready));
    const tracks=list.map(a=>[a.effect.target===icon?'icon':'group',a.effect.getTiming().duration,a.effect.getTiming().easing]);
    const frames=[];
    for(let t=0;t<200;t++){
     for(const a of list)a.currentTime=t;
     frames.push([group.getBoundingClientRect().height,Number(getComputedStyle(group).opacity),parseFloat(getComputedStyle(icon).rotate)]);
    }
    for(const a of list)a.finish();
    return {tracks,frames};
   });
   if(!small&&!rtl)console.log(open,data.tracks,data.frames[100]);
   await page.waitForTimeout(100);
   assert.equal(await page.locator('.fui-NavSubItemGroup').count(),Number(open));
   tests.push({small,rtl,open,...data});
  }
  await page.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
