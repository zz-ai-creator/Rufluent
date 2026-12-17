const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const out=path.resolve(__dirname,'../.local/field-icon-pixels');
fs.mkdirSync(out,{recursive:true});
async function capture(){
 const field=fs.readFileSync(path.resolve(__dirname,'../base/field.slint'),'utf8');
 for(const icon of ['DiamondDismiss','Warning','CheckmarkCircle']){
  const svg=fs.readFileSync(path.resolve(__dirname,'../icons/fluent/'+icon+'12Filled.svg'),'utf8');
  assert.ok(field.includes(svg.match(/ d="([^"]+)"/)[1]),'Field path drift: '+icon);
 }
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'field-icons.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 try{
  for(const dpi of [100,125,150,175,200]){
   const page=await browser.newPage({viewport:{width:768,height:432},deviceScaleFactor:dpi/100});
   await page.setContent('<body style="margin:0"><div id="root"></div></body>');
   await page.addScriptTag({content:code});
   await page.waitForSelector('.fui-Field__validationMessageIcon');
   const boxes=await page.locator('.fui-Field').evaluateAll(fields=>fields.map(f=>{
    const icon=f.querySelector('.fui-Field__validationMessageIcon');
    if(!icon)return null;
    const {x,y,width,height}=icon.getBoundingClientRect();
    return {x,y,width,height,color:getComputedStyle(icon).color};
   }));
   assert.equal(boxes.length,108);
   assert.equal(boxes.filter(Boolean).length,90);
   fs.writeFileSync(path.join(out,dpi+'.json'),JSON.stringify(boxes));
   await page.screenshot({path:path.join(out,dpi+'.png')});
   await page.close();
  }
 }finally{await browser.close()}
}
capture().catch(e=>{console.error(String(e).slice(0,500));process.exitCode=1});
