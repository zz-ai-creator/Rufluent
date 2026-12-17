const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const percent=Number(process.argv[2]);
assert([100,125,150,175,200].includes(percent));
const dir=path.resolve(__dirname,'../.local/toggle-dpi-'+percent);
fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 const tests=[];
 try{
  for(const [kind,width,height,count] of [['checkbox',768,384,48],['switch',640,384,24],['toggle-wrap',800,560,20]]){
   const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,kind+'.jsx')],loader:{'.svg':'dataurl'},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
   const p=await browser.newPage({viewport:{width,height},deviceScaleFactor:percent/100,reducedMotion:'reduce'});
   await p.setContent('<body style="margin:0"><div id="root"></div>');
   await p.addScriptTag({content:code});
   for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true]){
    const c={id:tests.length,kind,scheme,rtl,width,height,percent};
    await p.evaluate(o=>show(o),c);
    await p.evaluate(()=>document.fonts.ready.then(()=>new Promise(resolve=>requestAnimationFrame(()=>resolve()))));
    c.boxes=await p.locator('.fui-Checkbox,.fui-Switch').evaluateAll(els=>els.map(el=>{
     const result={};
     for(const [name,box] of Object.entries({root:el,indicator:el.querySelector('[class*="__indicator"]'),label:el.querySelector('label'),mark:el.querySelector('.fui-Label__required')})){
      if(!box)continue;
      const {x,y,right,bottom}=box.getBoundingClientRect();
      result[name]=[x,y,right,bottom].map(v=>Math.round(v*devicePixelRatio));
     }
     return result;
    }));
    assert.equal(c.boxes.length,count);
    assert.equal(c.boxes.filter(b=>b.mark).length,kind==='toggle-wrap'?10:0);
    await p.screenshot({path:path.join(dir,'react-'+c.id+'.png')});
    tests.push(c);
   }
   await p.close();
  }
  fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests),'utf8');
 }finally{await browser.close()}
})();
