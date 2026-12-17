const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/tour');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tour.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const assert=require('node:assert/strict');
 const dark=false,brand=false,offset=false,count=false;for(const rtl of [false,true]){
 const cfg={dark,brand,offset,rtl,count};
 const p=await browser.newPage({viewport:{width:416,height:340}});
 p.on('pageerror',err=>console.error(err.message));
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);await p.getByText("Explore").click();await p.mouse.move(8,8);
 await p.waitForSelector('.fui-TeachingPopoverSurface',{timeout:2500});
 await p.waitForTimeout(520);
 const keys=['Tab','Tab','ArrowRight','ArrowLeft','End','Home','Tab','Tab','Tab','Tab',rtl?'ArrowLeft':'ArrowRight','Enter'];
 const expected=['Skip','Workspace',rtl?'Workspace':'Shortcuts',rtl?'Shortcuts':'Workspace','Sharing','Workspace','Next','dismiss','Skip','Workspace','Shortcuts','Shortcuts'];
 for(const [i,key] of keys.entries()){
  await p.keyboard.press(key);await p.waitForTimeout(80);
  const [focus,value]=await p.evaluate(()=>[document.activeElement.getAttribute('aria-label')||document.activeElement.innerText,window.current]);
  assert.equal(focus,expected[i],key);
  assert.equal(value,key==='Enter'?'Shortcuts':undefined);
 }
 await p.close();
 }
 }finally{await browser.close()}
})();