const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/slider-uia');
fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  for(const name of ['slider','color-area','channels']){
   const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,name+'.jsx')],loader:{'.svg':'dataurl'},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
   const p=await browser.newPage();
   await p.setContent('<div id="root"></div>');
   await p.addScriptTag({content:code});
   for(const rtl of [false,true]){
    await p.evaluate(rtl=>show({scheme:0,rtl,vertical:true,step:1,id:Number(rtl)}),rtl);
    const spec=await p.getByRole('slider').evaluateAll(els=>Object.fromEntries(els.map(el=>[el.getAttribute('aria-label'),{
     enabled:!el.disabled,value:Number(el.value),minimum:Number(el.min||0),maximum:Number(el.max||100),
     step:Number(el.step||1),orientation:el.getAttribute('aria-orientation')==='vertical'?2:1
    }])));
    assert.equal(Object.keys(spec).length,name==='slider'?16:name==='channels'?5:4);
    fs.writeFileSync(path.join(dir,name+'-'+(rtl?'rtl':'ltr')+'-react.json'),JSON.stringify(spec,null,2));
   }
   await p.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
