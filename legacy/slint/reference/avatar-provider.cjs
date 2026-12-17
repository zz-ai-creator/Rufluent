const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/avatar-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'avatar-provider.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:948,height:616}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(let i=0;i<18;i++){
  const cfg={scheme:i>>1,rtl:!!(i%2)};
  await p.evaluate(o=>show(o),cfg);
  await p.waitForTimeout(120);
  const boxes=await p.locator('.fui-AvatarGroup').evaluateAll(groups=>groups.map(g=>[...g.children].map(el=>el.getBoundingClientRect().toJSON())));
  assert.equal(boxes.length,44);
  fs.writeFileSync(path.join(dir,i+'.json'),JSON.stringify(cfg));
  fs.writeFileSync(path.join(dir,'boxes-'+i+'.json'),JSON.stringify(boxes));
  await p.screenshot({path:path.join(dir,'react-'+i+'.png')});
 }
 }finally{await browser.close()}
})();
