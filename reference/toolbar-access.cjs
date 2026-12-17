const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toolbar');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toolbar.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 for(const rtl of [false,true])for(const vertical of [false,true]){
 const id=(vertical?'column':'row')+(rtl?'-rtl':'');
 const p=await browser.newPage({viewport:vertical?{width:160,height:400}:{width:400,height:100}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),{id,rtl,vertical,size:'medium'});
 const frames=[];
 for(const action of ['','Italic','Right','Bold','Left']){
   if(action)await p.locator('[aria-label='+action+']').click();
   const tree=await p.locator('[role=toolbar]').ariaSnapshot();
   assert.ok(tree.startsWith('- toolbar "Format":')&&tree.includes('- radiogroup:'));
   frames.push({action,tree});
 }
 fs.writeFileSync(path.join(dir,id+'.json'),JSON.stringify(frames));
 await p.close();
 }
 }finally{await browser.close()}
})();
