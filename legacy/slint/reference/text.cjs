const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/text');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'text.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const gray=process.argv.includes('--grayscale');
 const browser=await chromium.launch({channel:'chrome',args:gray?['--disable-lcd-text']:[]});
 try{
 const tests=[];
 for(const scheme of [0,1]) for(const family of [0,1,2]){
  const id=tests.length;
  const p=await browser.newPage({viewport:{width:960,height:520}});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  await p.evaluate(c=>window.show(c),{scheme,family});
  await p.waitForSelector('.fui-Text');
  await p.evaluate(()=>document.fonts.ready);
  const boxes=await p.locator('.fui-Text').evaluateAll(nodes=>nodes.map(n=>{
   const {x,y,width,height}=n.getBoundingClientRect(),s=getComputedStyle(n);
   return {x,y,width,height,font:s.fontFamily,size:s.fontSize,weight:s.fontWeight};
  }));
  assert.equal(boxes.length,48);
  await p.screenshot({path:path.join(dir,(gray?'gray-':'')+id+'.png')});
  const client=await p.context().newCDPSession(p);
  await client.send('DOM.enable');
  await client.send('CSS.enable');
  const {root}=await client.send('DOM.getDocument');
  const {nodeIds}=await client.send('DOM.querySelectorAll',{nodeId:root.nodeId,selector:'.fui-Text'});
  for(let i=0;i<boxes.length;i++){
   const {fonts}=await client.send('CSS.getPlatformFontsForNode',{nodeId:nodeIds[i]});
   boxes[i].faces=fonts.map(f=>f.postScriptName);
  }
  if(!scheme)console.log(boxes.filter((_,i)=>i%12===2).map(b=>b.faces));
  tests.push({id,scheme,family,boxes});
  await p.close();
 }
 if(!gray)fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
