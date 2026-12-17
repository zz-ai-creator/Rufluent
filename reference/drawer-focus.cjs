const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/drawer-focus');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'drawer-focus.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const rtl of [false,true])for(const compact of [false,true])for(const footerless of [false,true]){
 const c={id:tests.length,rtl,compact,footerless,steps:[]};
 const p=await browser.newPage({viewport:{width:540,height:440}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),c);
 for(const key of ['Tab','Enter','Shift+Tab','Tab',...Array((compact?3:5)-(footerless?(compact?1:2):0)).fill('Tab'),'Escape','Enter',...(compact?[]:['Tab']),'Enter','Enter',...Array((compact?2:3)-(footerless?1:0)).fill('Tab'),'Enter',...(footerless?['Escape']:[]),'Tab']){
 await p.keyboard.press(key);
 await p.waitForTimeout(['Enter','Escape'].includes(key)?430:55);
 const step=await p.evaluate(key=>({key,focus:document.activeElement.ariaLabel||document.activeElement.innerText,events:events.join(''),open:!!document.querySelector('.fui-OverlayDrawer')}),key);
 c.steps.push(step);
 }
 assert.equal(c.steps.at(-1).focus,'Outside');
 assert.equal(c.steps.at(-1).events,footerless?'OpenDismissOpenCloseOpenBrowseDismiss':'OpenDismissOpenCloseOpenSave');
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
