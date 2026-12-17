const vmUtf8=require('../tools/utf8.cjs');
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const scoped=process.argv.includes("--themes");
const dir=path.resolve(__dirname,scoped?"../.local/persona-themes":'../.local/persona');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'persona.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const gray=process.argv.includes('--grayscale');
 const browser=await chromium.launch({channel:'chrome',args:gray?['--disable-lcd-text']:[]});
 try{
 const p=await browser.newPage({locale:"en-US",viewport:{width:1248,height:960}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const tests=[];
 for(const scheme of scoped?Array.from({length:9},(_,i)=>i):[undefined])for(const dark of scoped?[false]:[false,true])for(const rtl of [false,true])for(const compact of [false,true])for(const lines of scoped?[1,4]:[1,2,3,4]){
  const id=tests.length;
  tests.push({scheme,dark,rtl,compact,lines,id});
  await p.evaluate(windowCase=>window.show(windowCase),tests[id]);
  await p.locator(`[data-id="${id}"]`).waitFor({timeout:2500});
  if(scoped&&!gray){
   const styles=await p.locator('.fui-Persona').evaluateAll(nodes=>nodes.map(el=>{
    const parent=el.getBoundingClientRect();
    return ['primaryText','secondaryText','tertiaryText','quaternaryText'].map(key=>{
     const slot=el.querySelector('.fui-Persona__'+key);
     if(!slot)return null;
     const r=slot.getBoundingClientRect(),css=getComputedStyle(slot);
     return [css.fontFamily.split(',')[0].replaceAll('"',''),parseFloat(css.fontSize),+css.fontWeight,parseFloat(css.lineHeight),css.color,r.y-parent.y,r.x-parent.x,r.width];
    })
   }));
   fs.writeFileSync(path.join(dir,id+".styles.json"),JSON.stringify(styles));
  }
  const regions=await p.locator('.fui-Persona').evaluateAll(els=>els.map(el=>Array.from(el.children,c=>{
   const {x,y,width,height}=c.getBoundingClientRect();
   return [Array.from(c.classList).find(s=>s.startsWith("fui-Persona__")).slice(13),x,y,width,height];
  })));
  assert.equal(regions.length,36);
  assert(regions.every(r=>r.length===lines+1));
  if(gray)assert.deepEqual(regions,JSON.parse(vmUtf8.read(path.join(dir,id+".json"))));
  else fs.writeFileSync(path.join(dir,id+".json"),JSON.stringify(regions));
  await p.screenshot({path:path.join(dir,(gray?"gray-":"")+id+".png")});
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
