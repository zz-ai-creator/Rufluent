const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const grayscale=process.argv.includes('--diagnose-grayscale');
const dir=path.resolve(__dirname,'../.local/label',grayscale?'grayscale':'.');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'label.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:grayscale?['--disable-lcd-text']:[]});
 try{
  const tests=[],p=await browser.newPage({viewport:{width:600,height:320}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true]){
   const id=tests.length;
   await p.evaluate(o=>show(o),{scheme,rtl});
   await p.waitForSelector('label');
   await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
   const boxes=await p.locator('label').evaluateAll(els=>els.map(el=>{
    const rect=r=>[r.x,r.y,r.width,r.height];
    const range=document.createRange();
    range.selectNodeContents(el.firstChild);
    const mark=el.querySelector('.fui-Label__required');
    if(mark&&mark.getAttribute('aria-hidden')!=='true')throw Error('mark exposed');
    return {box:rect(el.getBoundingClientRect()),text:rect(range.getBoundingClientRect()),mark:mark&&rect(mark.getBoundingClientRect())};
   }));
   assert.equal(boxes.length,24);
   assert.equal(boxes.filter(x=>x.mark).length,18);
   await p.screenshot({path:path.join(dir,id+'.png')});
   tests.push({id,scheme,rtl,boxes});
  }
  fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
