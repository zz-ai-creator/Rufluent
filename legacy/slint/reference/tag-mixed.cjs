const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tag-mixed');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tag-mixed.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];

 for(const rtl of [false,true])for(const mouse of [false,true]){
   const p=await browser.newPage({viewport:{width:740,height:100}});
   await p.setContent('<div id="root"></div>');
   await p.addScriptTag({content:code});
   await p.evaluate(o=>show(o),{rtl});
   await p.waitForSelector('[data-part=b]');
   const next=rtl?'ArrowLeft':'ArrowRight',back=rtl?'ArrowRight':'ArrowLeft';
   const steps=[];
   for(const key of mouse?['a','d','c','d','e','a','f','fs','g','b','cs','e']:['Tab',next,'Enter',next,next,'Delete','Space',next,next,next,back,'Home','End','Backspace','Home','Delete','End','Enter','Home',next,'Backspace','Home','Enter']){
     let point;
     if(mouse){
       const r=await p.locator('[data-part='+key+']').boundingBox();
       point=[Math.round(r.x+r.width/2),Math.round(r.y+r.height/2)];
       await p.mouse.click(...point);
     }else await p.keyboard.press(key);
     await p.waitForTimeout(65);
     steps.push(await p.evaluate(({key,point})=>({key,point,events:window.events,focus:document.activeElement.dataset.part??'',
        parts:Array.from(document.querySelectorAll('[data-part]'),el=>el.dataset.part)}),{key,point}));
   }
   tests.push({rtl,steps,mouse});
   await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
