const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/tree-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tree-provider.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:360,height:200}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 let id=0;
 for(const scheme of [0,1,7])for(const rtl of [false,true])for(const small of [false,true])for(const marked of [false,true]){
  const cfg={scheme,rtl,small,marked};
  await p.evaluate(o=>{document.documentElement.dir=o.rtl?'rtl':'ltr';show(o)},{id,...cfg});
  await p.waitForTimeout(240);
  await p.screenshot({path:path.join(dir,id+'.png')});
  fs.writeFileSync(path.join(dir,id+'.json'),JSON.stringify(cfg));
  id++;
 }
 }finally{await browser.close()}
})();
