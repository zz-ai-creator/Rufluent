const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/select-group');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'select-group.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true]){
 const id=tests.length;
 const p=await browser.newPage({viewport:{width:568,height:370}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),{dark,rtl});
 const first=p.getByRole("combobox",{name:"Source"});
 await first.waitFor({timeout:2500});
 assert.equal(await first.inputValue(),"b");
 const steps=[];
 for(const key of ["Tab","ArrowDown","ArrowDown","End","Home","r","r","Home","Space","r","r","Escape","Home","Enter","ArrowDown","End","Home","ArrowDown","Tab"]){
  if(key==="Space")await p.waitForTimeout(1100);
  await p.keyboard.press(key);
  await p.waitForTimeout(85);
  steps.push(await p.evaluate(k=>{
    const s=document.querySelector("select");
    return {key:k,index:s.selectedIndex,value:s.value,focus:document.activeElement.getAttribute("aria-label"),events:[...events]};
  },key));
 }
 tests.push({id,dark,rtl,steps});
 await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
