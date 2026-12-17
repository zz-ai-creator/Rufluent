const {chromium}=require('playwright-core'),path=require('node:path'),assert=require('node:assert/strict');
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'button-focus.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const fs=require('node:fs');
const times=[0,1,10,20,30,40,50,60,70,80,90,99,100];
async function run(){
 const rows=[];
 for(const scale of [1,1.25,1.5,1.75,2]){
  const browser=await chromium.launch({channel:'chrome',args:['--force-device-scale-factor='+scale]});
  try{
    for(const scheme of [7,8]){
     const p=await browser.newPage({viewport:null});
     assert.equal(await p.evaluate(()=>devicePixelRatio),scale);
     await p.setContent('<!doctype html><div id="root"></div>');
     await p.addScriptTag({content:code});
     await p.evaluate(scheme=>show({scheme}),scheme);
     await p.waitForTimeout(150);
     for(const direction of ['enter','exit']){
      await p.keyboard.press('Tab');
      const samples=await p.evaluate(times=>{
       const b=document.querySelector('button');
       const a=b.getAnimations().filter(t=>/^border-(top|bottom|left|right)-width$/.test(t.transitionProperty));
       if(a.length!==4)throw Error('Missing border transition');
       a.forEach(t=>t.pause());
       return times.map(t=>{
        a.forEach(animation=>animation.currentTime=t);
        return {
         border:Math.round(parseFloat(getComputedStyle(b).borderTopWidth)*devicePixelRatio),
         height:b.getBoundingClientRect().height*devicePixelRatio
        };
       });
      },times);
      rows.push({scale,scheme,direction,times,samples});
      await p.evaluate(()=>document.getAnimations().forEach(a=>a.finish()));
     }
     await p.close();
    }
 }finally{await browser.close()}
 }
 assert.equal(rows.length,20);
 fs.writeFileSync(path.resolve(__dirname,'../.local/button-border.json'),JSON.stringify(rows));
}
run().catch(e=>{console.error(e);process.exitCode=1});
