const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/divider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'divider.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const scale of [1,1.25,1.5,1.75,2]){
 const p=await browser.newPage({deviceScaleFactor:1,locale:"en-US",viewport:{width:960*scale,height:640*scale}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.evaluate(s=>document.body.style.zoom=s,scale);
 await p.addScriptTag({content:code});

 for(const dark of [false,true])for(const rtl of [false,true])for(const inset of [false,true]){
  const id=tests.length;
  tests.push({dark,rtl,inset,id,scale});
  await p.evaluate(windowCase=>window.show(windowCase),tests[id]);
  await p.locator(`[data-id="${id}"]`).waitFor({timeout:2500});
  const regions=await p.getByRole('separator').evaluateAll(els=>els.map(el=>{
   const {x,y,width,height}=el.parentElement.getBoundingClientRect();
   const style=getComputedStyle(el,"::before"),node=el.firstElementChild;
   const b=node?.getBoundingClientRect();
   return {x,y,width,height,orientation:el.getAttribute("aria-orientation"),stroke:style.borderTopColor.match(/\d+/g).map(Number),
      label:node?.textContent,linked:node?.id===el.getAttribute('aria-labelledby'),box:b&&[b.x,b.y,b.width,b.height]};
  }));
  assert.equal(regions.length,96);
  for(const [i,r] of regions.entries()){
    assert.equal(r.orientation,i%24>=12?"vertical":"horizontal");
    if(i%4)assert(r.linked);
  }
  fs.writeFileSync(path.join(dir,id+".json"),JSON.stringify(regions));
  await p.screenshot({path:path.join(dir,id+".png")});
 }
 await p.close();
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
