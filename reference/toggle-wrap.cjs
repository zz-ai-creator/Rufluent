const schemes=Array.from({length:9},(_,i)=>i);
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/toggle-wrap');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toggle-wrap.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({reducedMotion:"reduce",viewport:{width:800,height:560}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const scheme of schemes)for(const rtl of [false,true]){
   const c={id:tests.length,scheme,rtl};
   await p.evaluate(o=>show(o),c);
   await p.waitForTimeout(80);
   c.boxes=await p.locator('.fui-Checkbox,.fui-Switch').evaluateAll(els=>els.map(el=>{
    const boxes=[el,el.querySelector('[class*="__indicator"]'),el.querySelector('label'),el.querySelector('.fui-Label__required')];
    return boxes.filter(Boolean).map(box=>{
      const {x,y,width,height}=box.getBoundingClientRect();
      return [x,y,width,height].map(Math.round);
    });
   }));
   assert.equal(c.boxes.length,20);
   assert.equal(c.boxes.filter(b=>b.length===4).length,10);
   await p.screenshot({path:path.join(dir,'react-'+c.id+'.png')});
   tests.push(c);
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
