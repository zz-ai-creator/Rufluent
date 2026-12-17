const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dropdown=process.argv.includes('--dropdown');
const dir=path.resolve(__dirname,dropdown?'../.local/dropdown-themes':'../.local/combo-themes');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'combo-themes.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:840,height:656}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 let id=0;
 for(const scheme of [0,1,2,3,4,5,6,7,8])for(const rtl of [false,true])for(const filled of [false,true]){
  const cfg={scheme,rtl,filled,dropdown};
  await p.evaluate(o=>{window.events='';document.documentElement.dir=o.rtl?'rtl':'ltr';show(o)},{id,...cfg});
  await p.waitForTimeout(240);
  const boxes=await p.evaluate(dropdown=>[...document.querySelectorAll(dropdown?'.fui-Dropdown':'.fui-Combobox')].map(e=>{
    const b=e.getBoundingClientRect(),input=e.querySelector(dropdown?'button':'input'),style=getComputedStyle(input);
    return {x:b.x,y:b.y,w:b.width,h:b.height,font:style.fontFamily,size:style.fontSize,invalid:input.getAttribute('aria-invalid'),disabled:input.disabled};
  }),dropdown);
  fs.writeFileSync(path.join(dir,id+'.boxes'),JSON.stringify(boxes));
  fs.writeFileSync(path.join(dir,id+'.json'),JSON.stringify(cfg));
  await p.screenshot({path:path.join(dir,id+'.png')});id++;
 }
 }finally{await browser.close()}
})();
