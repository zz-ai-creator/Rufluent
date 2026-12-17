const vmUtf8=require('../tools/utf8.cjs');
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const wrap=process.argv.includes('--wrap');
const scoped=process.argv.includes("--themes");
const dir=path.resolve(__dirname,scoped?"../.local/spinner-themes":wrap?'../.local/spinner-wrap':'../.local/spinner');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'spinner.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const gray=process.argv.includes('--grayscale');
 const browser=await chromium.launch({channel:'chrome',args:gray?['--disable-lcd-text']:[]});
 try{
 const tests=[];
 for(const reduced of scoped||wrap?[false]:[false,true]){
 const p=await browser.newPage({viewport:{width:960,height:768},reducedMotion:reduced?"reduce":"no-preference"});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const cdp=scoped?await p.context().newCDPSession(p):null;
 if(cdp){await cdp.send("DOM.enable");await cdp.send("CSS.enable")}
 for(const scheme of scoped?Array.from({length:9},(_,i)=>i):[undefined])for(const dark of scoped?[false]:[false,true])for(const rtl of [false,true]){
  for(const label of wrap?["Loading workspace settings","Saving your changes","正在加载工作区设置","Loading"]:["Loading"]){
  const id=tests.length;
  await p.evaluate(o=>show(o),{scheme,dark,rtl,id,label});
  await p.locator(`[data-id="${id}"]`).waitFor({timeout:2500});
  await p.waitForFunction(()=>document.getAnimations().length>=48,undefined,{timeout:2500});
  await p.evaluate(()=>{for(const a of document.getAnimations()){a.pause();a.currentTime=0}});
  const regions=await p.getByRole('progressbar').evaluateAll(els=>els.map(el=>{
    const box=c=>{if(!c)return null;const {x,y,width,height}=c.getBoundingClientRect();return [x,y,width,height]};
    const label=el.querySelector('.fui-Spinner__label');
    const style=label&&getComputedStyle(label);
    const font=label&&[style.fontFamily,parseFloat(style.fontSize),+style.fontWeight,parseFloat(style.lineHeight),style.color,label.textContent];
    return [box(el.querySelector('.fui-Spinner__spinner')),box(label),label?label.id===el.getAttribute('aria-labelledby'):true,font];
  }));
  if(!cdp)regions.forEach(r=>r.pop());
  if(cdp){
    const {root}=await cdp.send("DOM.getDocument");
    const {nodeIds}=await cdp.send("DOM.querySelectorAll",{nodeId:root.nodeId,selector:".fui-Spinner__label"});
    assert.equal(nodeIds.length,40);
    for(const row of regions.filter(r=>r[1])){
      const {fonts}=await cdp.send("CSS.getPlatformFontsForNode",{nodeId:nodeIds.shift()});
      assert.equal(fonts.length,1);
      row[3].push(fonts[0].familyName,fonts[0].postScriptName);
    }
  }
  assert.equal(regions.length,48);
  regions.forEach(([r,l,linked],i)=>{assert(linked);assert.equal(r[2],16+4*Math.floor(i/6))});
  if(gray)assert.deepEqual(regions,JSON.parse(vmUtf8.read(path.join(dir,id+".json"))));
  else fs.writeFileSync(path.join(dir,id+".json"),JSON.stringify(regions));
  for(const phase of scoped||wrap?[0.5]:[0,0.125,0.25,0.375,0.5,0.625,0.75,0.875]){
   const n=tests.length;
   const duration=await p.evaluate(t=>{
    const animations=document.getAnimations();
    for(const a of animations){a.pause();a.currentTime=t*a.effect.getTiming().duration}
    return document.querySelector('.fui-Spinner__spinner').getAnimations()[0].effect.getTiming().duration;
   },phase);
   assert.equal(duration,reduced?1800:1500);
   tests.push({scheme,id:n,label,dark,rtl,reduced,phase,regions:id});
   if(!gray||scoped||phase===0)await p.screenshot({path:path.join(dir,(gray?"gray-":"")+n+".png")});
  }
 }
 }
 await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
