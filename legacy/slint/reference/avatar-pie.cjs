const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/avatar-pie');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'avatar-pie.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 for(const dark of [0,1]) for(const rtl of [0,1]){
 const p=await browser.newPage({locale:"en-US",viewport:{width:640,height:560}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.evaluate(o=>Object.assign(window,o),{dark,rtl});
 await p.addScriptTag({content:code});
 await p.locator("button").last().waitFor();
 await p.evaluate(async()=>{await document.fonts.ready;await Promise.all(Array.from(document.images,img=>img.decode()))});
 await p.mouse.move(630,550);
 await p.screenshot({path:path.join(dir,`react-${dark}-${rtl}.png`)});
 await p.locator("button").nth(3).click();
 await p.getByText("Katherine Johnson",{exact:true}).waitFor();
 assert.deepEqual(await p.locator(".fui-AvatarGroupItem__overflowLabel").allTextContents(),["Ada Lovelace","Grace Hopper","Alan Turing","Katherine Johnson"]);
 await p.mouse.move(630,550);
 await p.screenshot({path:path.join(dir,`popup-${dark}-${rtl}.png`),animations:"disabled"});
 await p.close();
 }
 }finally{await browser.close()}
})();
