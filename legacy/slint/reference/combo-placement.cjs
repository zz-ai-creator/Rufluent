const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/combo-placement');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'combobox.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const height of [320,240,180])for(const top of [20,Math.floor((height-32)/2),Math.floor((height-32)/2)+1,Math.floor(height*0.59),height-54]){
  const id=tests.length,rtl=!!(id%2),cfg={id,scheme:0,rtl,top};
  const p=await browser.newPage({viewport:{width:300,height}});
  await p.setContent('<!doctype html><html dir="'+(rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('.fui-Combobox');
  await p.keyboard.press('Tab');await p.keyboard.press('ArrowDown');await p.waitForTimeout(280);
  const rect=await p.locator('[role=listbox]').boundingBox();
  tests.push({...cfg,height,rect});console.log(height,top,rect);
  await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
