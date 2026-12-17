const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/select');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'select.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const dark of [false,true])for(const rtl of [false,true]){
 const id=tests.length;
 const p=await browser.newPage({viewport:{width:864,height:540}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),{dark,rtl});
 const selects=p.getByRole("combobox");
 await selects.last().waitFor({timeout:2500});
 assert.equal(await selects.count(),36);
 await p.mouse.move(860,530);
 await p.screenshot({path:path.join(dir,id+".png")});
 const first=selects.first();
 await first.hover();
 await p.screenshot({path:path.join(dir,id+"-hover.png")});
 await p.mouse.move(860,530);
 await p.keyboard.press("Tab");
 await p.waitForTimeout(320);
 await p.screenshot({path:path.join(dir,id+"-focus.png")});
 assert(await first.evaluate(e=>document.activeElement===e));
 const steps=[];
 for(const key of ["ArrowDown","ArrowDown","ArrowUp","End","ArrowDown","Home","r","r","e"]){
    await p.keyboard.press(key);
    steps.push({key,value:await first.inputValue(),events:await p.evaluate(()=>events.length)});
 }
 tests.push({id,dark,rtl,steps});
 await p.evaluate(()=>{events.length=0;show({controlled:true})});
 await p.waitForTimeout(100);
 await first.focus();await p.keyboard.press("ArrowDown");
 assert.equal(await first.inputValue(),"a");
 assert.deepEqual(await p.evaluate(()=>events),["c"]);
 await p.evaluate(()=>show({skipFirst:true}));
 await p.waitForTimeout(100);
 assert.equal(await first.inputValue(),"c");
 await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
