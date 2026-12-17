const path=require("node:path"),assert=require("node:assert/strict");
const {chromium}=require("playwright-core");
assert.equal(require("./node_modules/@fluentui/react-components/package.json").version,"9.75.0");
const code=require("esbuild").buildSync({entryPoints:[path.join(__dirname,"locale-data.jsx")],write:false,bundle:true,minify:true,define:{"process.env.NODE_ENV":'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:"chrome"});
 try {
  for(const percent of [100,125,150]){
   const p=await browser.newPage({viewport:{width:560,height:750},deviceScaleFactor:percent/100,locale:"zh-CN"});
   await p.setContent('<!doctype html><html lang="zh-CN"><body style="margin:0"><div id="root"></div></body></html>');
   await p.addScriptTag({content:code});
   await p.waitForSelector('[role=gridcell]',{timeout:5000});
   await p.evaluate(()=>document.fonts.ready);
   const metrics=await p.evaluate(()=>[document.compatMode,...["th","td",".fui-TableCellLayout__main"].map(sel=>{
    const style=getComputedStyle(document.querySelector(sel));return [style.fontSize,style.lineHeight];
   })]);
   assert.deepEqual(metrics,["CSS1Compat",...Array(3).fill(["14px","20px"])]);
   await p.mouse.move(555,365);
   await p.screenshot({path:path.resolve(__dirname,"../.local/locale-react-"+percent+".png"),animations:"disabled"});
   await p.close();
  }
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
