const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tag-mixed');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tag-mixed.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];


 for(const rtl of [false,true]){
   const p=await browser.newPage();
   await p.setContent('<div id="root"></div>');
   await p.addScriptTag({content:code});
   await p.evaluate(rtl=>show({rtl,deferred:true}),rtl);
   await p.waitForSelector('[data-part=b]');
   const next=rtl?'ArrowLeft':'ArrowRight',back=rtl?'ArrowRight':'ArrowLeft';
   const steps=[];
   for(const key of ['Tab',next,next,'Delete',next,next,'=abdefg','Enter','Home','Delete',
      '=adefg','End','Delete','=adef','Backspace','=ade','Enter','=abcefg','Home',next,next,
      '=acbefg','Enter','=abefg','End','Delete',back,'=abef','Enter',
      next,'=bABCDEFGHIJKLMNOPQRSTf','Delete','=bABCDEFGHIJKLMNOPQRST', 'Home',
      '=bABCDEFGHIJKLMNOPQRSTcf','Delete',next,'=fABCDEFGHIJKLMNOPQRSTc',
      'Backspace','=fABCDEFGHIJKLMNOPQRST',back,next,'Home','End']){
     if(key.startsWith('='))await p.evaluate(order=>window.updateTags(order),key.slice(1));
     else await p.keyboard.press(key);
     await p.waitForTimeout(75);
     steps.push(await p.evaluate(key=>({key,events:window.events,focus:document.activeElement.dataset.part??''}),key));
   }
   tests.push({rtl,steps});
   await p.close();
 }
 fs.writeFileSync(path.join(dir,'deferred.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
